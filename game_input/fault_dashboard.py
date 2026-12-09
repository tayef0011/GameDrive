"""Read-only dashboard for the GameDrive fault correction pipeline."""
import argparse
import math
from contextlib import ExitStack, closing

OUTPUT_NAME = 'GameDrive Corrected Controller'


def axis_fraction(value, minimum, maximum, centered=False):
    if maximum <= minimum:
        raise ValueError('Invalid axis range')
    value = max(minimum, min(maximum, value))
    fraction = (value - minimum) / (maximum - minimum)
    return 2 * fraction - 1 if centered else fraction


def magnitude(x, y):
    return math.hypot(x, y) * 100


def snapshot(device, e):
    axes = device.capabilities(absinfo=False).get(e.EV_ABS, [])
    result = {}
    for code in (e.ABS_X, e.ABS_Y, e.ABS_Z, e.ABS_RZ):
        if code in axes:
            info = device.absinfo(code)
            result[code] = (info.value, axis_fraction(info.value, info.min, info.max,
                                                     code in (e.ABS_X, e.ABS_Y)))
    return result, set(device.active_keys())


def run(source_path, output_path):
    import tkinter as tk
    from evdev import InputDevice, ecodes as e
    if source_path == output_path:
        raise ValueError('Choose two different devices')
    bg, panel, muted, white = '#111827', '#1e293b', '#94a3b8', '#f1f5f9'
    raw_color, fixed_color = '#fb7185', '#34d399'
    with ExitStack() as stack:
        source = stack.enter_context(closing(InputDevice(source_path)))
        output = stack.enter_context(closing(InputDevice(output_path)))
        if source.name == OUTPUT_NAME or output.name != OUTPUT_NAME:
            raise ValueError('Select the original input as source and GameDrive Corrected Controller as output')
        for device in (source, output):
            axes = device.capabilities(absinfo=False).get(e.EV_ABS, [])
            if not all(c in axes for c in (e.ABS_X, e.ABS_Y)):
                raise ValueError('Both devices must expose ABS_X and ABS_Y')
        root = tk.Tk()
        root.title('GameDrive | Fault Correction Lab')
        root.configure(bg=bg)
        root.geometry('960x680')
        root.minsize(760, 600)
        tk.Label(root, text='GAMEDRIVE / FAULT CORRECTION LAB', font=('Sans', 20, 'bold'), bg=bg, fg=white).pack(pady=(20, 2))
        status = tk.StringVar(value='LIVE  |  Independent Linux device monitoring')
        tk.Label(root, textvariable=status, bg=bg, fg=muted, font=('Sans', 11)).pack(pady=(0, 14))
        body = tk.Frame(root, bg=bg)
        body.pack(fill='both', expand=True, padx=16)
        body.grid_columnconfigure(0, weight=1, uniform='panels')
        body.grid_columnconfigure(1, weight=1, uniform='panels')
        body.grid_rowconfigure(0, weight=1)
        panels = []
        for index, (label, device, color) in enumerate((('RAW INPUT', source, raw_color), ('VIRTUAL OUTPUT', output, fixed_color))):
            frame = tk.Frame(body, bg=panel, padx=12, pady=10)
            frame.grid(row=0, column=index, sticky='nsew', padx=6)
            tk.Label(frame, text=label, fg=color, bg=panel, font=('Sans', 16, 'bold')).pack()
            tk.Label(frame, text=device.name, fg=muted, bg=panel, wraplength=335).pack(pady=(2, 5))
            canvas = tk.Canvas(frame, width=240, height=240, bg=panel, highlightthickness=0)
            canvas.pack()
            canvas.create_oval(12,12,228,228,outline=muted,width=2)
            canvas.create_line(12,120,228,120,fill=muted, dash=(3,6))
            canvas.create_line(120,12,120,228,fill=muted, dash=(3,6))
            dot=canvas.create_oval(110,110,130,130,fill=color,outline='')
            xy=tk.StringVar(); tk.Label(frame,textvariable=xy,fg=white,bg=panel,font=('Mono',12)).pack()
            mag=tk.StringVar(); tk.Label(frame,textvariable=mag,fg=muted,bg=panel).pack(pady=(1,10))
            bars={}
            for code, name in ((e.ABS_Z,'LEFT TRIGGER'),(e.ABS_RZ,'RIGHT TRIGGER')):
                var=tk.StringVar(); tk.Label(frame,textvariable=var,fg=white,bg=panel).pack(anchor='w')
                bar=tk.Canvas(frame,width=235,height=12,bg='#334155',highlightthickness=0)
                bar.pack(anchor='w',pady=(2,7))
                rect=bar.create_rectangle(0,0,0,12,fill=color,outline='')
                bars[code]=(var,bar,rect,name)
            buttons=tk.StringVar(); tk.Label(frame,textvariable=buttons,fg=white,bg=panel,wraplength=320,justify='left').pack(anchor='w',pady=6)
            panels.append((canvas,dot,xy,mag,bars,buttons))
        footer=tk.StringVar(value='')
        tk.Label(root,textvariable=footer,fg=muted,bg=bg,wraplength=720,font=('Sans',10)).pack(pady=8)
        tk.Button(root,text='Close monitor',command=root.destroy,bg='#334155',fg=white,activebackground='#475569',relief='flat',padx=14,pady=5).pack(pady=(0,12))
        def refresh():
            try:
                mags=[]
                for device, widgets in zip((source, output), panels):
                    # Drain pending events; ioctl snapshots remain authoritative.
                    try:
                        for _ in device.read():
                            pass
                    except BlockingIOError:
                        pass
                    values, pressed = snapshot(device,e)
                    canvas,dot,xy,mag,bars,buttons=widgets
                    x,nx=values[e.ABS_X]; y,ny=values[e.ABS_Y]
                    cx,cy=120+108*nx,120+108*ny
                    canvas.coords(dot,cx-10,cy-10,cx+10,cy+10)
                    xy.set(f'X {x:+6d}    Y {y:+6d}')
                    m=magnitude(nx,ny); mags.append(m)
                    mag.set(f'Nominal-center displacement: {m:.1f}%')
                    for code,(var,bar,rect,name) in bars.items():
                        if code in values:
                            val,fraction=values[code]
                            var.set(f'{name}   {val}  ({fraction*100:.0f}%)')
                            bar.coords(rect,0,0,235*fraction,12)
                        else:
                            var.set(name+'   N/A'); bar.coords(rect,0,0,0,12)
                    names=[]
                    for code in sorted(pressed):
                        name=e.BTN.get(code,str(code))
                        names.append('/'.join(name) if isinstance(name,list) else str(name))
                    buttons.set('Buttons: '+(', '.join(names) if names else 'Released'))
                footer.set(f'Displacement difference: {mags[0]-mags[1]:+.1f} percentage points  |  25 Hz display  |  Not a latency benchmark')
            except (OSError, ValueError) as exc:
                status.set(f'Monitor stopped: {exc}')
                footer.set('Device disconnected or unavailable. Close and restart after reconnecting.')
                return
            root.after(40,refresh)
        root.after(0,refresh)
        root.mainloop()


def main():
    parser=argparse.ArgumentParser(description=__doc__)
    parser.add_argument('--source',required=True)
    parser.add_argument('--output',required=True)
    args=parser.parse_args()
    try:
        run(args.source,args.output)
    except (OSError,ValueError,ImportError) as exc:
        parser.exit(1,f'Error: {exc}\n')


if __name__=='__main__':
    main()
