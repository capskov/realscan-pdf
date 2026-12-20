"""Optical-style image pipeline adapted from the contributed Style 2 prototype.

Designed as an approximation; parameters do not identify a specific printer or scanner.
PDF I/O, color guards, protected regions and output metadata are handled by the CLI.
"""
from typing import Tuple
import cv2
import numpy as np


def _make_smooth_noise(
    h: int,
    w: int,
    sigma: float,
    rng: np.random.Generator,
    anisotropy: Tuple[float, float] = (1.0, 1.0),
) -> np.ndarray:
    """Zero-mean, unit-std Gaussian-smoothed noise field with optional (x, y) anisotropy."""
    raw = rng.standard_normal((h, w)).astype(np.float32)
    sx = max(0.3, sigma * anisotropy[0])
    sy = max(0.3, sigma * anisotropy[1])
    ksize_x = int(max(3, 2 * round(2.5 * sx) + 1))
    ksize_y = int(max(3, 2 * round(2.5 * sy) + 1))
    smooth = cv2.GaussianBlur(raw, (ksize_x, ksize_y), sigmaX=sx, sigmaY=sy)
    std = float(smooth.std())
    if std > 1e-6:
        smooth /= std
    return smooth


def generate_roller_field(h: int, w: int, rng: np.random.Generator) -> np.ndarray:
    """
    Generate elongated vertical texture inspired by paper transport:
      - Fine column-oriented bands (1-3 px wide) running continuously top-to-bottom
      - Subtle vertical evolution so streaks aren't mathematically rigid straight lines
    Returns zero-mean, roughly unit-std float32 (H, W).
    """
    # 1. Persistent narrow vertical drum streaks (1D column profile + slight vertical drift)
    col_fine = rng.standard_normal((1, w)).astype(np.float32)
    col_fine = cv2.GaussianBlur(col_fine, (3, 1), sigmaX=0.65, sigmaY=0.1)
    col_mid = rng.standard_normal((1, w)).astype(np.float32)
    col_mid = cv2.GaussianBlur(col_mid, (7, 1), sigmaX=1.8, sigmaY=0.1)
    col_base = 0.65 * col_fine / max(1e-6, col_fine.std()) + 0.35 * col_mid / max(1e-6, col_mid.std())
    persistent = np.repeat(col_base, h, axis=0)

    # 2. Quasi-vertical slowly evolving roller tracks (strong vertical elongation)
    tracks_fine = _make_smooth_noise(h, w, 1.0, rng, anisotropy=(0.65, 22.0))
    tracks_med = _make_smooth_noise(h, w, 1.0, rng, anisotropy=(1.35, 36.0))

    # 3. Very subtle horizontal micro-jitter (scanner feed step)
    feed_line = rng.standard_normal((h, 1)).astype(np.float32)
    feed_line = np.repeat(feed_line / max(1e-6, feed_line.std()), w, axis=1)

    field = 0.42 * persistent + 0.33 * tracks_fine + 0.20 * tracks_med + 0.05 * feed_line
    field /= max(1e-6, float(field.std()))
    return field


def generate_paper_field(
    h: int,
    w: int,
    rng: np.random.Generator,
    grain_strength: float = 1.0,
    color_drift: float = 1.0,
) -> Tuple[np.ndarray, np.ndarray]:
    """
    Create:
      - paper_rgb: float32 (H, W, 3) in [0, 1], crisp neutral office white (~254-255, R-B ~ -0.05)
                   with subtle organic paper grain.
      - fiber_norm: float32 (H, W) in [-1, 1], used for edge modulation.
    """
    mid = cv2.resize(_make_smooth_noise(h // 2 + 1, w // 2 + 1, 2.0, rng), (w, h), interpolation=cv2.INTER_CUBIC)
    fiber_v = _make_smooth_noise(h, w, 0.85, rng, anisotropy=(0.65, 3.2))
    fine = _make_smooth_noise(h, w, 0.50, rng)

    fiber_raw = 0.35 * mid + 0.40 * fiber_v + 0.25 * fine
    fiber_raw /= max(1e-6, float(fiber_raw.std()))
    fiber_norm = np.clip(fiber_raw / 2.6, -1.0, 1.0)

    base_lum = 254.7 + (1.35 * grain_strength) * fiber_norm
    micro = rng.normal(0.0, 0.90 * grain_strength, (h, w)).astype(np.float32)
    base_lum = np.clip(base_lum + micro, 241.0, 255.0)

    # Minimal neutral/cool localized drift (no warm yellow cast)
    drift_r = cv2.resize(_make_smooth_noise(h // 8 + 1, w // 8 + 1, 6.0, rng), (w, h), interpolation=cv2.INTER_CUBIC)
    drift_g = cv2.resize(_make_smooth_noise(h // 8 + 1, w // 8 + 1, 6.0, rng), (w, h), interpolation=cv2.INTER_CUBIC)
    drift_b = cv2.resize(_make_smooth_noise(h // 8 + 1, w // 8 + 1, 6.0, rng), (w, h), interpolation=cv2.INTER_CUBIC)

    paper_rgb = np.empty((h, w, 3), dtype=np.float32)
    paper_rgb[:, :, 0] = base_lum + (0.50 * color_drift) * drift_r - 0.08 * color_drift
    paper_rgb[:, :, 1] = base_lum + (0.45 * color_drift) * drift_g
    paper_rgb[:, :, 2] = base_lum + (0.55 * color_drift) * drift_b + 0.08 * color_drift

    n_flecks = int(0.000012 * h * w)
    if n_flecks > 0:
        ys = rng.integers(0, h, size=n_flecks)
        xs = rng.integers(0, w, size=n_flecks)
        vals = rng.uniform(180.0, 234.0, size=n_flecks).astype(np.float32)
        for y, x, v in zip(ys, xs, vals):
            paper_rgb[y, x, :] = np.minimum(paper_rgb[y, x, :], v)

    return np.clip(paper_rgb / 255.0, 0.0, 1.0), fiber_norm


def apply_ink_paper_coupling(
    gray_src: np.ndarray,
    fiber_norm: np.ndarray,
    roller_field: np.ndarray,
    rng: np.random.Generator,
    toner_rgb: Tuple[float, float, float] = (89.0, 100.0, 94.0),
    bleed_strength: float = 1.0,
    roller_strength: float = 1.0,
    ink_tooth: float = 1.0,
    edge_rim: float = 1.0,
) -> np.ndarray:
    """
    Simulate realistic office laser toner with dominant vertical roller striations,
    electrostatic edge-darkening rim, and paper-modulated Kanungo edge perturbation.
    """
    h, w = gray_src.shape
    ink = np.clip((255.0 - gray_src.astype(np.float32)) / 255.0, 0.0, 1.0)

    # 1. Subtle sub-pixel paper-coupled displacement (more slight wobble horizontally along roller)
    dx_field = cv2.GaussianBlur(0.5 * fiber_norm + 0.5 * np.clip(roller_field * 0.4, -1.0, 1.0), (5, 5), 0.9)
    dy_field = cv2.GaussianBlur(np.roll(fiber_norm, 2, axis=1), (5, 5), 0.9)
    amp = 0.28 * bleed_strength
    grid_x, grid_y = np.meshgrid(np.arange(w, dtype=np.float32), np.arange(h, dtype=np.float32))
    ink_warped = cv2.remap(
        ink,
        grid_x + amp * dx_field,
        grid_y + amp * dy_field,
        interpolation=cv2.INTER_LINEAR,
        borderMode=cv2.BORDER_CONSTANT,
        borderValue=0.0,
    )

    # 2. Distance-transform Kanungo boundary perturbation
    binary = (ink_warped > 0.38).astype(np.uint8)
    dist_in = cv2.distanceTransform(binary, cv2.DIST_L2, 3)
    dist_out = cv2.distanceTransform(1 - binary, cv2.DIST_L2, 3)

    edge_grain = _make_smooth_noise(h, w, 0.55, rng)
    edge_field = 0.45 * fiber_norm + 0.35 * np.clip(edge_grain / 2.2, -1.0, 1.0) + 0.20 * np.clip(roller_field / 2.2, -1.0, 1.0)

    band_out = np.exp(-((dist_out / 0.95) ** 2)) * (dist_out > 0.0)
    band_in = np.exp(-((dist_in / 0.95) ** 2)) * (dist_in > 0.0)

    creep = np.clip(edge_field - 0.16, 0.0, 1.0) * band_out * (0.42 * bleed_strength)
    notch = np.clip(-edge_field - 0.20, 0.0, 1.0) * band_in * (0.26 * bleed_strength)

    # 3. Crisp edge tightening (keeps diagonal strokes tight before optical resampling)
    psf = cv2.GaussianBlur(ink_warped, (3, 3), 0.42)
    ink_coupled = np.clip(0.78 * ink_warped + 0.22 * psf + creep - notch, 0.0, 1.0)
    ink_tight = np.clip((ink_coupled - 0.10) / 0.80, 0.0, 1.0)
    ink_tight = ink_tight * ink_tight * (3.0 - 2.0 * ink_tight)
    ink_cov = 0.50 * ink_coupled + 0.50 * ink_tight

    # 4. Electrostatic laser-toner edge-darkening rim (1.0-2.2 px inner perimeter)
    rim_profile = np.exp(-(((dist_in - 1.25) / 1.15) ** 2)) * (dist_in > 0.0)
    rim_darken = rim_profile * (0.125 * edge_rim)

    # 5. DOMINANT VERTICAL ROLLER STRIATIONS inside strokes (NO blotchy isotropic clouds!)
    roller_tex = roller_field * (0.030 * roller_strength)
    # Fine high-frequency toner granule (isotropic only at 1px pixel scale, not big clouds)
    px_granule = rng.normal(0.0, 0.015 * ink_tooth, (h, w)).astype(np.float32)
    toner_tex = roller_tex + px_granule

    t_rgb = np.empty((h, w, 3), dtype=np.float32)
    for c in range(3):
        base_c = toner_rgb[c] / 255.0
        c_val = np.clip(base_c + toner_tex - rim_darken, 0.16, 0.60)
        t_rgb[:, :, c] = 1.0 - ink_cov * (1.0 - c_val)

    return np.clip(t_rgb, 0.0, 1.0)


def apply_effective_scan_resampling(
    page_rgb: np.ndarray,
    effective_scale: float = 0.72,
    sharpen: float = 0.35,
) -> np.ndarray:
    """
    Simulate the real scanner's slightly lower effective optical resolution + gentle sharpening.
    Produces authentic subtle stepped edges on diagonals ("not pure mosaic, not crisp vector").
    """
    if effective_scale >= 0.99:
        return page_rgb
    h, w, _ = page_rgb.shape
    sw = max(1, int(round(w * effective_scale)))
    sh = max(1, int(round(h * effective_scale)))
    # Downsample with area averaging (CCD/CIS sensor pixel integration)
    small = cv2.resize(page_rgb, (sw, sh), interpolation=cv2.INTER_AREA)
    # Mild scanner unsharp mask at native sensor scale
    if sharpen > 0:
        blur = cv2.GaussianBlur(small, (3, 3), 0.75)
        small = np.clip(small + sharpen * (small - blur), 0.0, 1.0)
    # Upsample back to document pixel grid with slight stepping (bilinear preserves mild blockiness)
    out = cv2.resize(small, (w, h), interpolation=cv2.INTER_LINEAR)
    return np.clip(out, 0.0, 1.0)


def apply_scanner_optics(
    page_rgb: np.ndarray,
    rng: np.random.Generator,
    lid_shadow: float = 1.0,
    edge_shadow: float = 1.0,
) -> np.ndarray:
    """Apply a stylized top lid shadow, edge shading and sensor noise."""
    h, w, _ = page_rgb.shape
    out = page_rgb.copy()

    if lid_shadow > 0:
        y = np.arange(h, dtype=np.float32)
        top_band = 1.0 - (0.52 * lid_shadow) * np.exp(-(y / 2.2))
        top_soft = 1.0 - (0.026 * lid_shadow) * np.exp(-(y / 16.0))
        out *= np.clip(top_band * top_soft, 0.35, 1.0)[:, None, None]

    if edge_shadow > 0:
        x = np.arange(w, dtype=np.float32)
        y = np.arange(h, dtype=np.float32)
        right_dist = w - 1 - x
        right_mult = 1.0 - (0.068 * edge_shadow) * np.exp(-(right_dist / 14.0))
        right_mult -= (0.016 * edge_shadow) * np.exp(-(right_dist / 85.0))
        left_mult = 1.0 - (0.016 * edge_shadow) * np.exp(-(x / 10.0))
        bot_dist = h - 1 - y
        bot_mult = 1.0 - (0.020 * edge_shadow) * np.exp(-(bot_dist / 12.0))

        out[:, :, 0] *= (right_mult * left_mult)[None, :] * bot_mult[:, None]
        out[:, :, 1] *= (right_mult * left_mult)[None, :] * bot_mult[:, None]
        out[:, :, 2] *= (right_mult * left_mult)[None, :] * bot_mult[:, None]

    shot = rng.normal(0.0, 0.0022, (h, w, 1)).astype(np.float32)
    return np.clip(out + shot, 0.0, 1.0)


def apply_micro_skew(page_rgb: np.ndarray, angle_deg: float) -> np.ndarray:
    """Subtle sheet-feed rotation with clean white fill."""
    if abs(angle_deg) < 1e-4:
        return page_rgb
    h, w, _ = page_rgb.shape
    mat = cv2.getRotationMatrix2D((w * 0.5, h * 0.5), angle_deg, 1.0)
    return cv2.warpAffine(
        page_rgb,
        mat,
        (w, h),
        flags=cv2.INTER_CUBIC,
        borderMode=cv2.BORDER_CONSTANT,
        borderValue=(0.996, 0.996, 0.996),
    )


def process_page(
    rgb_src: np.ndarray,
    rng: np.random.Generator,
    *,
    toner_rgb: Tuple[float, float, float] = (89.0, 100.0, 94.0),
    grain_strength: float = 1.0,
    color_drift: float = 1.0,
    bleed_strength: float = 1.0,
    roller_strength: float = 1.0,
    ink_tooth: float = 1.0,
    edge_rim: float = 1.0,
    effective_scale: float = 0.72,
    sharpen: float = 0.35,
    lid_shadow: float = 1.0,
    edge_shadow: float = 1.0,
    max_skew_deg: float = 0.16,
    preserve_color_accent: bool = True,
) -> np.ndarray:
    """Convert one uint8 RGB page into a realistic scanned uint8 RGB page."""
    h, w, _ = rgb_src.shape
    paper_rgb, fiber_norm = generate_paper_field(
        h, w, rng, grain_strength=grain_strength, color_drift=color_drift
    )
    roller_field = generate_roller_field(h, w, rng)
    gray = cv2.cvtColor(rgb_src, cv2.COLOR_RGB2GRAY)

    t_rgb = apply_ink_paper_coupling(
        gray,
        fiber_norm,
        roller_field,
        rng,
        toner_rgb=toner_rgb,
        bleed_strength=bleed_strength,
        roller_strength=roller_strength,
        ink_tooth=ink_tooth,
        edge_rim=edge_rim,
    )

    if preserve_color_accent:
        src_f = rgb_src.astype(np.float32) / 255.0
        max_c = src_f.max(axis=2)
        min_c = src_f.min(axis=2)
        color_mask = np.clip((max_c - min_c - 0.08) / 0.25, 0.0, 1.0)[:, :, None]
        bw_merged = paper_rgb * t_rgb
        color_merged = paper_rgb * np.clip(src_f + 0.05 * fiber_norm[:, :, None] * (1.0 - max_c[:, :, None]), 0.0, 1.0)
        merged = bw_merged * (1.0 - color_mask) + color_merged * color_mask
    else:
        merged = paper_rgb * t_rgb

    # Effective scanner optical sampling & slight edge stepping
    merged = apply_effective_scan_resampling(merged, effective_scale=effective_scale, sharpen=sharpen)

    angle = float(rng.uniform(-max_skew_deg, max_skew_deg)) if max_skew_deg > 0 else 0.0
    merged = apply_micro_skew(merged, angle)
    scanned = apply_scanner_optics(merged, rng, lid_shadow=lid_shadow, edge_shadow=edge_shadow)
    return np.clip(np.round(scanned * 255.0), 0, 255).astype(np.uint8)
