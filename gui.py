"""Optional Tkinter interface for the optimizer."""
import tkinter as tk
from tkinter import ttk, filedialog, messagebox
from threading import Thread
from queue import Queue, Empty
from optimizer import run


def main():
    root=tk.Tk(); root.title('Ecommerce Image Optimizer'); root.geometry('680x400')
    frame=ttk.Frame(root,padding=18); frame.pack(fill='both',expand=True); frame.columnconfigure(1,weight=1)
    source=tk.StringVar(); output=tk.StringVar(); width=tk.StringVar(value='900'); height=tk.StringVar(value='1350')
    limit=tk.StringVar(value='200'); fmt=tk.StringVar(value='JPEG'); mode=tk.StringVar(value='contain'); status=tk.StringVar(value='Ready / Hazır')
    def field(row,label,var):
        ttk.Label(frame,text=label).grid(row=row,column=0,sticky='w',pady=5)
        ttk.Entry(frame,textvariable=var).grid(row=row,column=1,sticky='ew',padx=8)
    def choose(var,folder):
        p=filedialog.askdirectory() if folder else filedialog.askopenfilename()
        if p: var.set(p)
    field(0,'Input / Kaynak',source); field(1,'Output / Çıktı',output)
    ttk.Button(frame,text='File / Dosya',command=lambda:choose(source,False)).grid(row=0,column=2)
    ttk.Button(frame,text='Folder / Klasör',command=lambda:choose(source,True)).grid(row=0,column=3)
    ttk.Button(frame,text='Folder / Klasör',command=lambda:choose(output,True)).grid(row=1,column=2)
    field(2,'Width / Genişlik',width); field(3,'Height / Yükseklik',height); field(4,'Size limit / KB',limit)
    for row,label,var,values in [(5,'Format',fmt,['JPEG','WEBP']),(6,'Crop / Kadraj',mode,['contain','cover','smart'])]:
        ttk.Label(frame,text=label).grid(row=row,column=0,sticky='w',pady=5)
        ttk.Combobox(frame,textvariable=var,values=values,state='readonly').grid(row=row,column=1,sticky='ew',padx=8)
    q=Queue()
    def poll():
        try: ok,msg=q.get_nowait()
        except Empty: root.after(150,poll); return
        button.config(state='normal'); status.set(msg)
        if not ok: messagebox.showerror('Error / Hata',msg)
    def start():
        try:
            if not source.get().strip() or not output.get().strip(): raise ValueError('Select input and output / Kaynak ve çıktı seçin')
            args=(source.get(),output.get(),int(width.get()),int(height.get()),fmt.get(),int(limit.get()),mode.get())
        except ValueError as exc: messagebox.showerror('Error / Hata',str(exc)); return
        def worker():
            try:
                rows=run(*args); ok=sum(r['status']=='ok' for r in rows)
                q.put((True,f'{ok}/{len(rows)} successful / başarılı. See report.csv.'))
            except Exception as exc: q.put((False,str(exc)))
        button.config(state='disabled'); status.set('Processing / İşleniyor…'); Thread(target=worker,daemon=True).start(); root.after(150,poll)
    button=ttk.Button(frame,text='Start / Başlat',command=start); button.grid(row=7,column=1,sticky='ew',pady=12)
    ttk.Label(frame,textvariable=status,wraplength=620).grid(row=8,column=0,columnspan=4,sticky='w')
    root.mainloop()

if __name__=='__main__': main()
