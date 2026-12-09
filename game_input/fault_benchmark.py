"""Reproducible synthetic correction and manual evdev latency benchmarks."""
import argparse
import math
import statistics
import time
import selectors
from contextlib import ExitStack, closing
from game_input.calibration import calibrate_stick
from game_input.fault_engine import correct_stick
from game_input.button_trigger import correct_trigger, ButtonDebouncer


def summarize(values):
    if not values:
        raise ValueError('No measurements')
    ordered = sorted(values)
    return {'count': len(values), 'mean': statistics.mean(values),
            'median': statistics.median(values),
            'p95': ordered[math.ceil(0.95 * len(values))-1], 'max': max(values)}


def print_stats(label, values, unit):
    stats = summarize(values)
    print(label, f"n={stats['count']} mean={stats['mean']:.3f} {unit} "
          f"median={stats['median']:.3f} p95={stats['p95']:.3f} max={stats['max']:.3f}")


def accuracy():
    samples = [(4500 + ((i % 11)-5)*100, -2000 + ((i % 7)-3)*50)
               for i in range(220)]
    axis = (-32767, 32767)
    x, y, dz = calibrate_stick(samples, axis, axis)
    raw = [math.hypot(*p) for p in samples]
    corrected = [math.hypot(*correct_stick(*p, x, y, dz)) for p in samples]
    print('Synthetic idle samples:', len(samples))
    print('Calibration:', x, y, 'deadzone:', dz)
    print(f'Mean idle magnitude: {statistics.mean(raw):.2f} -> {statistics.mean(corrected):.2f} units')
    print(f'Idle reduction: {100*(1-statistics.mean(corrected)/statistics.mean(raw)):.2f}%')
    print('Non-neutral corrected idle samples:', sum(v > 0 for v in corrected))
    for label, p, expected in [('right',(32767,y[1]),(32767,0)),
                                ('left',(-32767,y[1]),(-32767,0)),
                                ('up',(x[1],-32767),(0,-32767)),
                                ('down',(x[1],32767),(0,32767))]:
        actual = correct_stick(*p,x,y,dz)
        print(label, actual, 'PASS' if actual == expected else 'FAIL')
    for label, rest, maximum in [('Left',80,900),('Right',60,850)]:
        print(f'{label} trigger: rest {rest} -> {correct_trigger(rest,rest,maximum)}; '
              f'full {maximum} -> {correct_trigger(maximum,rest,maximum)}')
    transitions = []
    filt = ButtonDebouncer(20)
    for ms, state in [(0,1),(4,0),(8,1),(12,0),(16,1),(36,1),
                      (100,0),(104,1),(108,0),(112,1),(116,0),(136,0)]:
        result = filt.update(state, ms*1_000_000)
        if result is not None:
            transitions.append(result)
    print('Button bounce: 10 raw transitions ->',len(transitions),'stable transitions',transitions)
    return x, y, dz


def algorithm(iterations):
    x,y,dz = accuracy()
    samples = [(4500,-2000),(5000,-1900),(32767,-2000),(-32767,-2000),(4500,32767)]
    for i in range(1000):
        correct_stick(*samples[i%5],x,y,dz)
    timings = []
    for i in range(iterations):
        p = samples[i%5]
        start = time.perf_counter_ns()
        correct_stick(*p,x,y,dz)
        timings.append((time.perf_counter_ns()-start)/1000)
    print_stats('Stick algorithm only (includes timer overhead):',timings,'us')


def match_events(source, output):
    """Match each source event to a same-value output before next source change."""
    source = sorted(source)
    output = sorted(output)
    delays = []
    used = set()
    for i,(ts,value) in enumerate(source):
        end = source[i+1][0] if i+1 < len(source) else ts+1.0
        for j,(out_ts,out_value) in enumerate(output):
            if j not in used and value == out_value and ts <= out_ts < min(end,ts+1.0):
                used.add(j)
                delays.append((out_ts-ts)*1000)
                break
    return delays


def live(source_path, output_path, count, timeout):
    from evdev import InputDevice, ecodes as e
    if source_path == output_path:
        raise ValueError('Source and output must differ')
    with ExitStack() as stack:
        source = stack.enter_context(closing(InputDevice(source_path)))
        output = stack.enter_context(closing(InputDevice(output_path)))
        if source.name != 'GameDrive Fault Simulator' or output.name != 'GameDrive Corrected Controller':
            raise ValueError('Select the Fault Simulator and Corrected Controller in that order')
        # Open descriptors before measurement; both evdev clients use default realtime event timestamps.
        sel = stack.enter_context(selectors.DefaultSelector())
        sel.register(source.fd, selectors.EVENT_READ, 0)
        sel.register(output.fd, selectors.EVENT_READ, 1)
        records = [[],[]]
        start = time.monotonic()
        clock_offset = time.time()-start
        print(f'Ready: alternate simulator options 3 and 4, waiting about 1 second each. Target {count} source changes.',flush=True)
        finish = None
        while time.monotonic()-start < timeout:
            for key,_ in sel.select(0.1):
                dev = (source,output)[key.data]
                try:
                    for event in dev.read():
                        if event.type == e.EV_SYN and event.code == e.SYN_DROPPED:
                            raise ValueError('Event queue overflow; repeat benchmark')
                        if event.type == e.EV_ABS and event.code == e.ABS_X and abs(event.value)==32767:
                            if key.data == 0 and len(records[0]) >= count:
                                continue
                            records[key.data].append((event.timestamp(),event.value))
                            if key.data == 0:
                                print(f'Source changes: {len(records[0])}/{count}',flush=True)
                except BlockingIOError:
                    pass
            if len(records[0]) >= count and finish is None:
                finish = time.monotonic()+1
            if finish is not None and time.monotonic() >= finish:
                break
        if abs((time.time()-time.monotonic())-clock_offset)>0.01:
            raise ValueError('System clock changed during measurement; repeat')
        delays = match_events(*records)
        print(f'Source changes={len(records[0])}; matched={len(delays)}; unmatched={len(records[0])-len(delays)}')
        if delays:
            print_stats('Kernel event timestamp delay:',delays,'ms')
        else:
            raise ValueError('No matching events; verify movement and devices')
        if len(delays)!=count:
            print('INCOMPLETE: repeat for a full matched sample; do not report as a completed run.')


def main():
    parser=argparse.ArgumentParser(description=__doc__)
    sub=parser.add_subparsers(dest='mode',required=True)
    a=sub.add_parser('algorithm'); a.add_argument('--iterations',type=int,default=20000)
    l=sub.add_parser('live'); l.add_argument('--source',required=True); l.add_argument('--output',required=True)
    l.add_argument('--count',type=int,default=20); l.add_argument('--timeout',type=int,default=90)
    args=parser.parse_args()
    try:
        if args.mode=='algorithm':
            if args.iterations<1: raise ValueError('iterations must be positive')
            algorithm(args.iterations)
        else:
            if args.count<1 or args.timeout<1: raise ValueError('count and timeout must be positive')
            live(args.source,args.output,args.count,args.timeout)
    except (OSError,ValueError) as exc:
        parser.exit(1,f'Error: {exc}\n')
    except KeyboardInterrupt:
        parser.exit(130,'Benchmark cancelled\n')


if __name__=='__main__':
    main()
