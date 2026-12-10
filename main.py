import contextlib
import io
import threading
import webbrowser
import yaml
from flask import Flask, render_template, request
from crud_operations import NetworkCRUDManager

app = Flask(__name__)


def load_devices(filepath="devices.yaml"):
    with open(filepath, "r", encoding="utf-8") as file:
        data = yaml.safe_load(file)
        return data.get("devices", [])


def open_browser():
    webbrowser.open_new("http://127.0.0.1:5000")


@app.route("/", methods=["GET", "POST"])
def index():
    devices = load_devices()
    logs = []
    selected_target = "ALL"
    selected_op = "1"

    if request.method == "POST":
        selected_target = request.form.get("target", "ALL")
        selected_op = request.form.get("operation", "1")

        targets = (
            devices
            if selected_target == "ALL"
            else [d for d in devices if d["name"] == selected_target]
        )

        for dev in targets:
            buffer = io.StringIO()
            with contextlib.redirect_stdout(buffer):
                manager = NetworkCRUDManager(dev)
                if manager.connect():
                    try:
                        dev_idx = devices.index(dev) + 1

                        if selected_op == "1":
                            lo_num = int(request.form.get("lo_num", "100"))
                            octet = request.form.get("octet", "10")
                            desc = request.form.get("desc", "Automated_Netmiko_CRUD")
                            ip_addr = f"10.{octet}.{dev_idx}.1"
                            manager.create_loopback(lo_num, ip_addr, "255.255.255.0", desc)

                        elif selected_op == "2":
                            dest = request.form.get("dest_net", "172.16.0.0")
                            mask = request.form.get("dest_mask", "255.255.0.0")
                            nh = request.form.get("next_hop", "192.168.56.1")
                            manager.create_static_route(dest, mask, nh)

                        elif selected_op == "3":
                            print(manager.read_interfaces())
                            print("\n" + manager.read_routing_table())

                        elif selected_op == "4":
                            manager.backup_running_config()

                        elif selected_op == "5":
                            lo_num = int(request.form.get("lo_num", "100"))
                            octet = request.form.get("octet", "20")
                            desc = request.form.get("desc", "Updated_via_Web_UI")
                            ip_addr = f"10.{octet}.{dev_idx}.1"
                            manager.update_loopback(lo_num, ip_addr, "255.255.255.0", desc)

                        elif selected_op == "6":
                            intf = request.form.get("intf_name", "Loopback100")
                            is_shutdown = request.form.get("intf_state") == "shutdown"
                            manager.update_interface_state(intf, shutdown=is_shutdown)

                        elif selected_op == "7":
                            lo_num = int(request.form.get("lo_num", "100"))
                            manager.delete_loopback(lo_num)

                        elif selected_op == "8":
                            dest = request.form.get("dest_net", "172.16.0.0")
                            mask = request.form.get("dest_mask", "255.255.0.0")
                            nh = request.form.get("next_hop", "192.168.56.1")
                            manager.delete_static_route(dest, mask, nh)

                    except Exception as e:
                        print(f"[{dev['name']}] Error: {e}")
                    finally:
                        manager.disconnect()

            logs.append(buffer.getvalue().strip())

    output_text = ("\n" + ("=" * 65) + "\n").join(logs) if logs else ""
    return render_template(
        "index.html",
        devices=devices,
        output=output_text,
        selected_target=selected_target,
        selected_op=selected_op,
    )


if __name__ == "__main__":
    threading.Timer(1.2, open_browser).start()
    app.run(host="127.0.0.1", port=5000, debug=False)