# Experience: Creating `ninfer:dgx-spark` Docker Image on DGX Spark (ARM64)

## Build Summary
- **Status**: Succeeded (exit code 0, zero Dockerfile/CMake/ARM64 errors)
- **Image Tag**: `ninfer:dgx-spark`
- **Build Command**: `./00_a_build_image.sh` (runs `docker build -f Dockerfile -t ninfer:dgx-spark /home/sono99/dev/thirdparty/ninfer`)
- **Total Wall-Clock Time**: `10m14.590s` (cold build, including base image pulls)
- **Hardware / Arch**: DGX Spark (ARM64 / aarch64)

## Stage Timings
- **Base images** (`nvidia/cuda:13.1.2-devel-ubuntu24.04` & `nvidia/cuda:13.1.2-runtime-ubuntu24.04`): ~30s resolve/pull
- **Build context transfer**: `0.5s` (`82.64MB`)
- **apt-get install** (both `build` and `stage-1` runtime): `13.3s` each
- **CMake + Ninja compile** (`-DCMAKE_BUILD_TYPE=Release -DNINFER_TARGET=dgx_spark -DNINFER_BUILD_APPS=ON -DBUILD_TESTING=OFF -DNINFER_BUILD_BENCHMARKS=OFF --target ninfer ninfer-serve`): `532.9s` (~8m53s)
- **Artifact copy & image export**: `1.1s`

## Key Takeaways & Lessons Learned
1. **CUDA 13.1.2 on Ubuntu 24.04 ARM64**: Both `nvidia/cuda:13.1.2-devel-ubuntu24.04` and `nvidia/cuda:13.1.2-runtime-ubuntu24.04` work out of the box on DGX Spark.
2. **Driver stub symlink**: `ln -s /usr/local/cuda/lib64/stubs/libcuda.so /usr/local/cuda/lib64/libcuda.so.1` in the `build` stage is required so `ninfer` links cleanly without a host GPU driver mounted during `docker build`.
3. **CMake target**: `-DNINFER_TARGET=dgx_spark` with Ninja (`-G Ninja`) and `--parallel` compiles `ninfer` and `ninfer-serve` cleanly in ~9 minutes.
4. **Multi-stage runtime**: Copying `/build/apps/ninfer`, `/build/apps/ninfer-serve`, and `/build/lib/` into the `runtime` image keeps the final image lean while matching Ubuntu 24.04 shared libraries (`libavcodec60`, `libavformat60`, `libavutil58`, `libcurl4t64`, `libhwloc15`, `libjpeg-turbo8`, `libswscale7`, `liburing2`).
