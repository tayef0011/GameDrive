from evdev import UInput, AbsInfo, ecodes as e


def send_position(controller, x, y):
    controller.write(e.EV_ABS, e.ABS_X, x)
    controller.write(e.EV_ABS, e.ABS_Y, y)
    controller.syn()

    print(f"Raw position: X={x}, Y={y}")


def main():
    axis = AbsInfo(
        value=0,
        min=-32767,
        max=32767,
        fuzz=0,
        flat=0,
        resolution=0
    )

    capabilities = {
        e.EV_ABS: [
            (e.ABS_X, axis),
            (e.ABS_Y, axis)
        ],
        e.EV_KEY: [
            e.BTN_SOUTH,
            e.BTN_TR
        ]
    }

    controller = UInput(
        capabilities,
        name="GameDrive Fault Simulator"
    )

    try:
        print("Faulty virtual gamepad created.")

        send_position(controller, 4500, -2000)

        while True:
            print("\n1. Idle drift")
            print("2. Small input noise")
            print("3. Full right")
            print("4. Full left")
            print("5. Full up")
            print("6. Full down")
            print("0. Exit")

            choice = input("Select: ")

            if choice == "1":
                send_position(controller, 4500, -2000)

            elif choice == "2":
                send_position(controller, 5000, -1900)

            elif choice == "3":
                send_position(controller, 32767, -2000)

            elif choice == "4":
                send_position(controller, -32767, -2000)

            elif choice == "5":
                send_position(controller, 4500, -32767)

            elif choice == "6":
                send_position(controller, 4500, 32767)

            elif choice == "0":
                break

            else:
                print("Invalid choice.")

    except KeyboardInterrupt:
        pass

    finally:
        controller.close()
        print("Fault simulator removed.")


if __name__ == "__main__":
    main()
