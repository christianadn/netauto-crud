import threading
import webbrowser
import yaml
from flask import Flask, render_template, request
from crud_operations import NetworkCRUDManager

app = Flask(__name__)

def load_devices(filepath="devices.yaml"):
    with open(filepath, "r") as file:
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

        targets = devices if selected_target == "ALL" else [
            d for d in devices if d["name"] == selected_target
        ]

        for dev in targets:
            manager = NetworkCRUDManager(dev)
            if not manager.connect():
                logs.append(f"[{dev['name']}] Connection failed (Timeout or Auth Error).")
                continue

            try:
                if selected_op == "1":  # CREATE Loopback
                    lo_num = request.form.get("lo_num", "100")
                    octet = request.form.get("octet", "10")
                    desc = request.form.get("desc", "Web_CRUD_Loopback")
                    # Unique third octet per device (1, 2, 3...)
                    dev_idx = devices.index(dev) + 1
                    ip_addr = f"10.{octet}.{dev_idx}.1"
                    out = manager.create_loopback(lo_num, ip_addr, "255.255.255.0", desc)
                    logs.append(f"[{dev['name']}] CREATE Loopback{lo_num} ({ip_addr}):\n{out}")

                elif selected_op == "2":  # CREATE Static Route
                    dest = request.form.get("dest_net", "172.16.0.0")
                    mask = request.form.get("dest_mask", "255.255.0.0")
                    nh = request.form.get("next_hop", "192.168.56.1")
                    out = manager.create_static_route(dest, mask, nh)
                    logs.append(f"[{dev['name']}] CREATE Static Route ({dest}):\n{out}")

                elif selected_op == "3":  # READ Interfaces & Routes
                    out = manager.read_status()
                    logs.append(f"[{dev['name']}] READ Status:\n{out}")

                elif selected_op == "4":  # READ Backup Running-Config
                    out = manager.backup_config()
                    logs.append(f"[{dev['name']}] READ Backup:\n{out}")

                elif selected_op == "5":  # UPDATE Loopback IP & Description
                    lo_num = request.form.get("lo_num", "100")
                    octet = request.form.get("octet", "20")
                    desc = request.form.get("desc", "Updated_via_Web_UI")
                    dev_idx = devices.index(dev) + 1
                    ip_addr = f"10.{octet}.{dev_idx}.1"
                    out = manager.update_loopback(lo_num, ip_addr, "255.255.255.0", desc)
                    logs.append(f"[{dev['name']}] UPDATE Loopback{lo_num} -> {ip_addr}:\n{out}")

                elif selected_op == "6":  # UPDATE Interface State
                    intf = request.form.get("intf_name", "Loopback100")
                    state = request.form.get("intf_state", "no shutdown")
                    out = manager.toggle_interface(intf, state)
                    logs.append(f"[{dev['name']}] UPDATE {intf} ({state}):\n{out}")

                elif selected_op == "7":  # DELETE Loopback
                    lo_num = request.form.get("lo_num", "100")
                    out = manager.delete_loopback(lo_num)
                    logs.append(f"[{dev['name']}] DELETE Loopback{lo_num}:\n{out}")

                elif selected_op == "8":  # DELETE Static Route
                    dest = request.form.get("dest_net", "172.16.0.0")
                    mask = request.form.get("dest_mask", "255.255.0.0")
                    nh = request.form.get("next_hop", "192.168.56.1")
                    out = manager.delete_static_route(dest, mask, nh)
                    logs.append(f"[{dev['name']}] DELETE Static Route ({dest}):\n{out}")

            except Exception as e:
                logs.append(f"[{dev['name']}] Error: {str(e)}")
            finally:
                manager.disconnect()

    output_text = "\n" + ("=" * 65) + "\n".join(logs) if logs else ""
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