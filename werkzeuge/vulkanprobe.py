"""Vulkan 1.0 ohne Anzeige. Grafik-Queue anlegen und sofort freigeben."""
import ctypes as c
import json
import os
import sys

U, P = c.c_uint32, c.c_void_p


class InstanceInfo(c.Structure):
    _fields_ = [("type", U), ("next", P), ("flags", U), ("app", P),
                ("layers", U), ("layer_names", P), ("extensions", U), ("names", P)]


class QueueInfo(c.Structure):
    _fields_ = [("type", U), ("next", P), ("flags", U), ("family", U),
                ("count", U), ("priority", c.POINTER(c.c_float))]


class DeviceInfo(c.Structure):
    _fields_ = [("type", U), ("next", P), ("flags", U), ("count", U),
                ("queues", c.POINTER(QueueInfo)), ("layers", U), ("layer_names", P),
                ("extensions", U), ("names", P), ("features", P)]


def probe():
    os.environ.update(__GL_SHADER_DISK_CACHE="0", MESA_SHADER_CACHE_DISABLE="true")
    vk = c.CDLL("libvulkan.so.1")
    instance, count = P(), U()
    ref = c.byref

    def check(code):
        if code:
            raise RuntimeError(f"VkResult {code}")

    check(vk.vkCreateInstance(ref(InstanceInfo(type=1)), None, ref(instance)))
    try:
        check(vk.vkEnumeratePhysicalDevices(instance, ref(count), None))
        devices = (P * count.value)()
        check(vk.vkEnumeratePhysicalDevices(instance, ref(count), devices))
        for handle in devices[:count.value]:
            physical = P(handle)
            # VkPhysicalDeviceProperties beginnt mit fünf 32-Bit-Werten und dem Namen.
            props = (c.c_uint64 * 512)()
            vk.vkGetPhysicalDeviceProperties(physical, props)
            name = bytes(props)[20:276].split(b"\0")[0].decode(errors="replace")
            families = U()
            vk.vkGetPhysicalDeviceQueueFamilyProperties(physical, ref(families), None)
            rows = ((U * 6) * families.value)()
            vk.vkGetPhysicalDeviceQueueFamilyProperties(physical, ref(families), rows)
            family = next((i for i, row in enumerate(rows) if row[0] & 1 and row[1]), None)
            if family is None:
                yield {"geraet": name, "fehler": "Keine Grafik-Queue"}
                continue
            queue = QueueInfo(2, None, 0, family, 1, c.pointer(c.c_float(1)))
            info = DeviceInfo(type=3, count=1, queues=c.pointer(queue))
            device, output = P(), P()
            code = vk.vkCreateDevice(physical, ref(info), None, ref(device))
            if code:
                yield {"geraet": name, "fehler": f"VkResult {code}"}
                continue
            try:
                vk.vkGetDeviceQueue(device, U(family), U(0), ref(output))
            finally:
                vk.vkDestroyDevice(device, None)
            yield {"geraet": name, "grafik_queue": bool(output)}
    finally:
        vk.vkDestroyInstance(instance, None)


if __name__ == "__main__":
    try:
        results = list(probe())
    except (OSError, RuntimeError) as error:
        sys.exit(str(error))
    print(json.dumps(results, ensure_ascii=False, indent=2))
    sys.exit(0 if any(row.get("grafik_queue") for row in results) else 1)
