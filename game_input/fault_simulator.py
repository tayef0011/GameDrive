import time
from evdev import UInput, AbsInfo, ecodes as e


def send_position(controller, x, y):
    controller.write(e.EV_ABS, e.ABS_X, x)
    controller.write(e.EV_ABS, e.ABS_Y, y)
    controller.syn()
    print(f'Raw position: X={x}, Y={y}')


def send_triggers(controller, left, right):
    controller.write(e.EV_ABS, e.ABS_Z, left)
    controller.write(e.EV_ABS, e.ABS_RZ, right)
    controller.syn()
    print(f'Raw triggers: L={left}, R={right}')


def bounce(controller, pressed):
    for state in [pressed, 1-pressed, pressed, 1-pressed, pressed]:
        controller.write(e.EV_KEY, e.BTN_SOUTH, state)
        controller.syn()
        print(f'Raw BTN_SOUTH={state}', flush=True)
        time.sleep(0.004)


def main():
    stick = AbsInfo(0, -32767, 32767, 0, 0, 0)
    trigger = AbsInfo(0, 0, 1023, 0, 0, 0)
    caps = {e.EV_ABS: [(e.ABS_X, stick), (e.ABS_Y, stick),
                       (e.ABS_Z, trigger), (e.ABS_RZ, trigger)],
            e.EV_KEY: [e.BTN_SOUTH, e.BTN_TR]}
    controller = UInput(caps, name='GameDrive Fault Simulator')
    positions = {'1': (4500, -2000), '2': (5000, -1900),
                 '3': (32767, -2000), '4': (-32767, -2000),
                 '5': (4500, -32767), '6': (4500, 32767)}
    try:
        print('Faulty virtual gamepad created.')
        send_position(controller, *positions['1'])
        send_triggers(controller, 80, 60)
        while True:
            print('\n1. Idle drift | 2. Small noise | 3. Right | 4. Left')
            print('5. Up | 6. Down | 7. Release triggers | 8. Full left trigger')
            print('9. Full right trigger | b. Bounce press | r. Bounce release | 0. Exit')
            choice = input('Select: ').strip().lower()
            if choice in positions:
                send_position(controller, *positions[choice])
            elif choice == '7':
                send_triggers(controller, 80, 60)
            elif choice == '8':
                send_triggers(controller, 900, 60)
            elif choice == '9':
                send_triggers(controller, 80, 850)
            elif choice == 'b':
                bounce(controller, 1)
            elif choice == 'r':
                bounce(controller, 0)
            elif choice == '0':
                break
            else:
                print('Invalid choice.')
    except KeyboardInterrupt:
        pass
    finally:
        controller.close()
        print('Fault simulator removed.')


if __name__ == '__main__':
    main()
