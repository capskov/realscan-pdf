"""Small realscan-pdf desktop interface; the CLI remains independently usable."""
import argparse
import base64
from io import BytesIO
import queue
import threading
import tkinter as tk
from time import perf_counter
from tkinter import filedialog, messagebox, ttk
from pathlib import Path
import sys

from PIL import Image
from gui_brand import logo

from gui_preview import detail_images, export_pdf, output_profile, render_preview

OPTIONS = ("方向墨纹 / Directional-200", "扫描光学 / Scan Optics")
PRESETS = ("directional-200", "scan-optics")
ZOOMS = ("400%", "600%", "800%", "1000%", "1200%", "1600%", "2000%", "2400%")


def duration(seconds):
    seconds=max(1,round(seconds))
    minutes,second=divmod(seconds,60)
    hours,minute=divmod(minutes,60)
    if hours: return f"{hours}:{minute:02}:{second:02}"
    return f"{minute}:{second:02}"


def photo_image(image,master):
    encoded=BytesIO()
    image.save(encoded,format="PNG")
    return tk.PhotoImage(data=base64.b64encode(encoded.getvalue()).decode("ascii"),master=master)


class App:
    def __init__(self, root, drop=False):
        self.root=root
        self.root.title("realscan-pdf")
        self.root.geometry("1050x660")
        self.root.configure(background="#edf2f8")
        t=ttk.Style(root)
        t.theme_use("clam")
        t.configure(".",font=("Segoe UI" if sys.platform=="win32" else "Helvetica",10))
        t.configure("TFrame",background="#edf2f8")
        t.configure("TLabel",background="#edf2f8",foreground="#253956")
        t.configure("TButton",padding=(10,5))
        t.configure("Accent.TButton",background="#245bca",foreground="white",font=("Segoe UI",10,"bold"))
        t.map("Accent.TButton",background=[("disabled","#a5b3c9"),("active","#194ba9")],
              foreground=[("disabled","#f5f7fb")])
        t.configure("TLabelframe",background="#edf2f8",bordercolor="#b9c9dc",borderwidth=1)
        t.configure("TLabelframe.Label",background="#edf2f8",foreground="#213658")
        t.configure("Status.TLabel",background="#dce7f3",foreground="#243c60")
        self.icon=photo_image(logo(64),root)
        self.root.iconphoto(True,self.icon)
        self.root.minsize(760,530)
        self.quality=tk.StringVar(root,value="quick")
        self.zoom=tk.StringVar(root,value="1200%")
        self.draw_job=None
        self.root.protocol("WM_DELETE_WINDOW",self.close)
        self.data=None
        self.src=None
        self.page=0
        self.point=None
        self.popup=None
        self.pending=False
        self.exporting=False
        self.responses=queue.Queue()
        self.images=[]
        self.popup_images=[]
        head=tk.Frame(root,bg="#122746")
        head.pack(fill="x")
        self.brand=photo_image(logo(44),root)
        tk.Label(head,image=self.brand,bg="#122746",bd=0).pack(side="left",padx=(13,10),pady=8)
        words=tk.Frame(head,bg="#122746")
        words.pack(side="left",pady=7,anchor="w")
        tk.Label(words,text="RealScan PDF",font=("Segoe UI" if sys.platform=="win32" else "Helvetica",18,"bold"),
                 anchor="w",bg="#122746",fg="#ffffff").pack(anchor="w")
        tk.Label(words,text="PDF 仿扫描预览  /  Print-and-scan preview",anchor="w",bg="#122746",
                 fg="#aac6e7").pack(anchor="w")
        bar=ttk.Frame(root,padding=(10,8))
        bar.pack(fill="x")
        self.open_button=ttk.Button(bar,text="打开 PDF… / Open",command=self.choose)
        self.open_button.pack(side="left")
        self.style=ttk.Combobox(bar,values=OPTIONS,state="readonly",width=26)
        self.style.current(0)
        self.style.bind("<<ComboboxSelected>>",lambda _:self.update_quality())
        self.style.pack(side="left",padx=8)
        self.preview_button=ttk.Button(bar,text="预览 / Preview",command=self.show_popup,state="disabled")
        self.preview_button.pack(side="right",padx=5)
        self.export_button=ttk.Button(bar,text="导出 / Export…",style="Accent.TButton",command=self.choose_export,state="disabled")
        self.export_button.pack(side="right")
        modebar=ttk.Frame(root,padding=(10,0,10,6))
        modebar.pack(fill="x")
        t.configure("Quality.Toolbutton",padding=(17,9),font=("Segoe UI" if sys.platform=="win32" else "Helvetica",12,"bold"),
                    background="#dce7f3",foreground="#253956")
        t.map("Quality.Toolbutton",background=[("disabled","#eaedf2"),("selected","#245bca"),("active","#c4d7f7")],
              foreground=[("disabled","#74819a"),("selected","#ffffff")])
        self.quality_buttons=[]
        for value,label in (("quick","快速 / Quick"),("fine","精细 / Fine")):
            button=ttk.Radiobutton(modebar,text=label,variable=self.quality,value=value,
                                   command=self.update_quality,style="Quality.Toolbutton",takefocus=True)
            button.pack(side="left",padx=(0,6))
            self.quality_buttons.append(button)
        self.quality_note=ttk.Label(modebar,padding=(5,0),text="")
        self.quality_note.pack(side="left")
        self.update_quality()
        self.filename=ttk.Label(root,text="拖入 PDF 或点「打开」 / Drop or open a PDF",padding=(10,2))
        self.filename.pack(fill="x")
        footer=ttk.Frame(root,padding=(10,5))
        footer.pack(side="bottom",fill="x")
        self.progress=ttk.Progressbar(footer,mode="determinate",maximum=1,value=0)
        self.progress.pack(side="left",fill="x",expand=True,padx=(0,10))
        self.progress_text=ttk.Label(footer,text="打开后估算 / Open to estimate")
        self.progress_text.pack(side="right")
        centre=ttk.Frame(root,padding=(10,7))
        centre.pack(fill="both",expand=True)
        self.split=ttk.Panedwindow(centre,orient="horizontal")
        self.split.pack(fill="both",expand=True)
        left=ttk.LabelFrame(self.split,text="整页定位 / Page",padding=5,width=196)
        self.split.add(left,weight=0)
        self.page_view=tk.Canvas(left,width=172,height=290,background="#dfe8f3",highlightthickness=0)
        self.page_view.pack(fill="both",expand=True)
        self.page_view.bind("<Button-1>",lambda e:self.pick(e,self.page_view))
        self.page_view.bind("<Configure>",self.queue_draw)
        pager=ttk.Frame(left)
        pager.pack(fill="x",pady=(6,0))
        self.prev=ttk.Button(pager,text="‹",width=4,command=lambda:self.change_page(-1),state="disabled")
        self.prev.pack(side="left")
        self.pagenum=ttk.Label(pager,text="0 / 0")
        self.pagenum.pack(side="left",expand=True)
        self.next=ttk.Button(pager,text="›",width=4,command=lambda:self.change_page(1),state="disabled")
        self.next.pack(side="right")
        detail=ttk.LabelFrame(self.split,text="局部对比 / Detail comparison",padding=8)
        self.split.add(detail,weight=1)
        self.zoom_bar(detail)
        ds=ttk.Frame(detail)
        ds.pack(fill="both",expand=True)
        self.detail_widgets=self.detail_pair(ds)
        ttk.Label(detail,text="点击左侧换位置，拖分隔线调宽度。 / Click page to move; drag divider to resize.",
                  justify="left").pack(anchor="w",pady=(7,0))
        self.root.after(80,lambda:self.split.sashpos(0,196))
        self.status=ttk.Label(root,style="Status.TLabel",padding=(10,6),text="输出保留原幅面，不覆盖原稿。 / Original is kept.")
        self.status.pack(side="bottom",fill="x")
        if drop:
            from tkinterdnd2 import DND_FILES
            for widget in (self.root,self.page_view,self.filename):
                widget.drop_target_register(DND_FILES)
                widget.dnd_bind("<<Drop>>",self.drop)
        self.root.after(60,self.poll)

    def zoom_bar(self,parent):
        bar=ttk.Frame(parent)
        bar.pack(fill="x",pady=(0,7))
        ttk.Label(bar,text="放大倍率 / Zoom").pack(side="left",padx=(0,8))
        control=ttk.Combobox(bar,textvariable=self.zoom,values=ZOOMS,state="readonly",width=9)
        control.pack(side="left")
        control.bind("<<ComboboxSelected>>",self.queue_draw)
        ttk.Button(bar,text="−",width=3,command=lambda:self.change_zoom(-1)).pack(side="left",padx=(6,0))
        ttk.Button(bar,text="+",width=3,command=lambda:self.change_zoom(1)).pack(side="left",padx=(4,0))
        ttk.Button(bar,text="1200%",command=self.reset_zoom).pack(side="right")

    def reset_zoom(self):
        self.zoom.set("1200%")
        self.queue_draw()

    def change_zoom(self,direction):
        z=ZOOMS.index(self.zoom.get())
        self.zoom.set(ZOOMS[max(0,min(len(ZOOMS)-1,z+direction))])
        self.queue_draw()

    def queue_draw(self,event=None):
        if self.draw_job is None:
            self.draw_job=self.root.after(35,self._perform_draw)

    def _perform_draw(self):
        self.draw_job=None
        self.draw_main()

    def detail_pair(self,parent):
        widgets=[]
        parent.rowconfigure(1,weight=1)
        for col,label in enumerate(("原稿 / Original","处理后 / Processed")):
            parent.columnconfigure(col,weight=1,uniform="matched-detail")
            ttk.Label(parent,text=label).grid(row=0,column=col,sticky="w",padx=(0,6))
            box=tk.Canvas(parent,width=1,height=1,background="#dfe8f3",highlightthickness=0)
            box.grid(row=1,column=col,sticky="nsew",padx=(0,5 if col==0 else 0),pady=(5,0))
            box.bind("<Configure>",self.queue_draw)
            widgets.append(box)
        return widgets

    def choose(self):
        if not self.pending:
            name=filedialog.askopenfilename(parent=self.root,filetypes=[("PDF","*.pdf")])
            if name: self.load(Path(name))

    def drop(self,event):
        files=self.root.tk.splitlist(event.data)
        if len(files)==1 and not self.pending:
            self.load(Path(files[0]))
        elif len(files)!=1:
            self.status.config(text="一次拖入一份 PDF / Drop one PDF at a time")

    def load(self,path):
        if path.suffix.lower()!=".pdf" or not path.is_file():
            self.status.config(text="请选择 PDF 文件 / Select a PDF file")
            return
        if self.popup and self.popup.winfo_exists():
            self.popup.destroy()
            self.popup=None
        self.src=path
        self.page=0
        self.point=None
        self.data=None
        self.draw_main()
        self.filename.config(text=path.name)
        self.refresh()

    def update_quality(self):
        _,dpi,jpeg=output_profile(PRESETS[self.style.current()],self.quality.get())
        self.quality_note.config(text=f"{dpi} DPI · "+("彩色 JPEG" if jpeg else "无损 / Lossless"))
        self.refresh()

    def refresh(self):
        if self.src and not self.pending:
            self.progress.configure(value=0)
            self.progress_text.config(text="测算中… / Estimating…")
            self.submit("preview",render_preview,self.src,self.page,PRESETS[self.style.current()],self.quality.get())
            self.status.config(text="正在生成整页和局部 / Rendering page and detail…")

    def submit(self,kind,fn,*args):
        self.pending=True
        self.exporting=kind=="export"
        self.sync_controls()
        def worker():
            try: self.responses.put((kind,fn(*args),None))
            except Exception as e: self.responses.put((kind,None,str(e)))
        threading.Thread(target=worker,daemon=kind!="export").start()

    def poll(self):
        try: kind,value,error=self.responses.get_nowait()
        except queue.Empty: pass
        else:
            if kind=="progress":
                done,total,elapsed=value
                self.progress.configure(maximum=total,value=done)
                if done==total:
                    label=f"{done}/{total} 页 · 正在保存 PDF / Saving…"
                else:
                    weights=getattr(self.data,"page_weights",())
                    left=(elapsed*sum(weights[done:])/sum(weights[:done])
                          if len(weights)==total and done else elapsed*(total-done)/max(done,1))
                    label=f"{done}/{total} 页 · 约剩 / ETA {duration(left)}"
                self.progress_text.config(text=label)
                self.root.after(0,self.poll)
                return
            self.pending=False
            self.exporting=False
            if error:
                if kind=="preview":
                    if self.popup and self.popup.winfo_exists():
                        self.popup.destroy()
                        self.popup=None
                    self.data=None
                    self.draw_main()
                self.progress_text.config(text="未完成 / Not completed")
                self.status.config(text=error)
            elif kind=="preview":
                self.data=value
                self.progress_text.config(text=f"{value.page_count} 页 · 预计 / Est. {duration(value.export_seconds)}")
                if self.point is None: self.point=value.default_point
                self.status.config(text=("已预览 / Ready · 可直接导出，或点击整页换局部。"
                                         if self.point is not None else
                                         "本页未找到深色笔画边缘，可点击整页选区。 / No dark stroke edge detected."))
                self.draw_main()
            else:
                self.progress_text.config(text=f"已完成 / Done · {duration(perf_counter()-self.export_start)}" if hasattr(self,"export_start") else "已完成 / Done")
                self.status.config(text=f"已导出 / Saved: {value}")
            self.sync_controls()
        self.root.after(60,self.poll)

    def sync_controls(self):
        ready=bool(self.data) and not self.pending
        for widget,enabled in ((self.open_button,not self.pending),(self.preview_button,ready),
                               (self.export_button,ready),(self.prev,ready and self.page>0),
                               (self.next,ready and self.page+1<self.data.page_count)):
            widget.config(state="normal" if enabled else "disabled")
        for button in self.quality_buttons:
            button.state(["disabled"] if self.pending else ["!disabled"])
        self.style.config(state="disabled" if self.pending else "readonly")
        self.pagenum.config(text=f"{self.page+1} / {self.data.page_count}" if self.data else "0 / 0")

    def change_page(self,offset):
        if self.data and not self.pending and 0<=self.page+offset<self.data.page_count:
            self.page+=offset
            self.point=None
            self.refresh()

    def draw_page(self,canvas,source,images):
        canvas.delete("all")
        card=source.copy()
        width=max(1,canvas.winfo_width())
        height=max(1,canvas.winfo_height())
        if width<=1: width=int(canvas.cget("width"))
        if height<=1: height=int(canvas.cget("height"))
        card.thumbnail((max(1,width-10),max(1,height-10)),Image.Resampling.LANCZOS)
        x,y=(width-card.width)//2,(height-card.height)//2
        photo=photo_image(card,canvas)
        images.append(photo)
        canvas.create_image(x,y,image=photo,anchor="nw")
        canvas.preview_bounds=(x,y,card.width,card.height)
        if self.point:
            a=x+round(self.point[0]*(card.width-1))
            b=y+round(self.point[1]*(card.height-1))
            canvas.create_rectangle(a-3,b-3,a+3,b+3,outline="#2c6cf2",width=2)

    def pick(self,event,canvas):
        if not self.data or self.pending or not hasattr(canvas,"preview_bounds"): return
        a,b,w,h=canvas.preview_bounds
        if a<=event.x<a+w and b<=event.y<b+h:
            self.point=((event.x-a)/max(w-1,1),(event.y-b)/max(h-1,1))
            self.draw_main()

    def draw_details(self,widgets,images):
        for box in widgets:
            box.delete("all")
        if not self.data or self.point is None:
            if self.data:
                for box in widgets:
                    box.create_text(box.winfo_width()//2,box.winfo_height()//2,
                                    text="无深色笔画",fill="#526c8a")
            return
        zoom=int(self.zoom.get().rstrip("%"))//100
        common_width=min(box.winfo_width() for box in widgets)
        common_height=min(box.winfo_height() for box in widgets)
        pixels=(max(1,(common_width-4)//zoom),max(1,(common_height-4)//zoom))
        for box,img in zip(widgets,detail_images(self.data,self.point,pixels,zoom=zoom)):
            photo=photo_image(img,box)
            images.append(photo)
            box.create_image(box.winfo_width()//2,box.winfo_height()//2,image=photo,anchor="center")

    def draw_main(self):
        if not hasattr(self,"detail_widgets"): return
        self.images=[]
        if self.data:
            self.draw_page(self.page_view,self.data.after,self.images)
        else:
            self.page_view.delete("all")
        self.draw_details(self.detail_widgets,self.images)
        if self.popup and self.popup.winfo_exists(): self.draw_popup()

    def show_popup(self):
        if not self.data or self.pending: return
        if self.popup and self.popup.winfo_exists():
            self.popup.lift()
            return
        self.popup=tk.Toplevel(self.root)
        self.popup.title("整页 + 1200% / Full page + detail")
        self.popup.geometry("1120x680")
        self.popup.minsize(780,510)
        rootpane=ttk.Panedwindow(self.popup,orient="horizontal")
        rootpane.pack(fill="both",expand=True,padx=8,pady=8)
        navigator=ttk.Frame(rootpane,width=187)
        rootpane.add(navigator,weight=0)
        self.popup_views=[]
        for label in ("原稿整页 / Original","处理后整页 / Processed"):
            frame=ttk.LabelFrame(navigator,text=label,padding=4)
            frame.pack(fill="both",expand=True,pady=2)
            cv=tk.Canvas(frame,width=159,height=210,background="#dfe8f3",highlightthickness=0)
            cv.pack(fill="both",expand=True)
            cv.bind("<Button-1>",lambda e,canvas=cv:self.pick(e,canvas))
            cv.bind("<Configure>",self.queue_draw)
            self.popup_views.append(cv)
        detail=ttk.LabelFrame(rootpane,text="局部对比 / Matched detail",padding=8)
        rootpane.add(detail,weight=1)
        self.zoom_bar(detail)
        ds=ttk.Frame(detail)
        ds.pack(fill="both",expand=True)
        self.popup_detail=self.detail_pair(ds)
        rootpane.after(80,lambda:rootpane.sashpos(0,187))
        self.queue_draw()

    def draw_popup(self):
        if not self.data or not hasattr(self,"popup_detail"): return
        self.popup_images=[]
        for cv,im in zip(self.popup_views,(self.data.before,self.data.after)):
            self.draw_page(cv,im,self.popup_images)
        self.draw_details(self.popup_detail,self.popup_images)

    def choose_export(self):
        if not self.data or self.pending: return
        name=filedialog.asksaveasfilename(parent=self.root,defaultextension=".pdf",
                                         filetypes=[("PDF","*.pdf")],
                                         initialfile=self.src.stem+"-realscan.pdf")
        if name:
            self.start_export(Path(name))

    def start_export(self,target):
        self.export_start=perf_counter()
        self.progress.configure(maximum=self.data.page_count,value=0)
        self.progress_text.config(text=f"0/{self.data.page_count} 页 · 约剩 / ETA {duration(self.data.export_seconds)}")
        def report(done,total):
            self.responses.put(("progress",(done,total,perf_counter()-self.export_start),None))
        self.submit("export",export_pdf,self.src,target,PRESETS[self.style.current()],report,self.quality.get())
        self.status.config(text="正在导出全部页 / Exporting all pages…")

    def close(self):
        if self.exporting:
            messagebox.showinfo("realscan-pdf","请等本次导出结束。 / Wait for the export to finish.",parent=self.root)
        else: self.root.destroy()


def make_root():
    try:
        from tkinterdnd2 import TkinterDnD
        return TkinterDnD.Tk(),True
    except (ImportError,RuntimeError):
        return tk.Tk(),False


def main():
    parser=argparse.ArgumentParser(description=__doc__)
    parser.add_argument("pdf",type=Path,nargs="?")
    args=parser.parse_args()
    root,drop=make_root()
    app=App(root,drop)
    if args.pdf: root.after(100,app.load,args.pdf)
    root.mainloop()


if __name__=="__main__":
    main()
