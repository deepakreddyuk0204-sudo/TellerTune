"""Phase 1: check that Python, MLX and the Mac's GPU work."""

import platform
from importlib.metadata import version

import mlx.core as mx

print("Python :", platform.python_version())
print("mlx    :", version("mlx"))
print("mlx-lm :", version("mlx-lm"))
print("Device :", mx.default_device())

# The GPU must be the device MLX uses, or training would be very slow.
assert mx.default_device().type == mx.gpu, "MLX is not using the GPU"

# Do the same sum on the GPU and the CPU. The answers should match.
a = mx.random.normal((1000, 1000))
b = mx.random.normal((1000, 1000))
on_gpu = mx.matmul(a, b, stream=mx.gpu)
on_cpu = mx.matmul(a, b, stream=mx.cpu)
biggest_gap = mx.abs(on_gpu - on_cpu).max().item()
print(f"Biggest GPU/CPU difference: {biggest_gap:.6f}")
assert biggest_gap < 0.01, "GPU and CPU answers do not match"

# Load the training code, so a missing package shows up now and not in Phase 4.
import mlx_lm.lora  # noqa: E402, F401

print("Setup OK")
