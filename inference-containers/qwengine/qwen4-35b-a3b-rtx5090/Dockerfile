# syntax=docker/dockerfile:1
FROM ubuntu:24.04 AS build

RUN apt-get update && apt-get install --yes --no-install-recommends \
    curl ca-certificates g++ python3 \
    && rm -rf /var/lib/apt/lists/*

RUN curl -LsSf https://astral.sh/uv/install.sh | sh
ENV PATH="/root/.local/bin:${PATH}"

WORKDIR /src
COPY . .

RUN uv venv /opt/venv --python 3.12 && \
    uv pip install --python /opt/venv/bin/python \
      "cmake==4.4.4" "ninja==1.13.2" \
      "nvidia-cuda-nvcc==13.4.92" \
      "nvidia-cuda-crt==13.4.92" \
      "nvidia-nvvm==13.4.92" \
      "nvidia-cuda-runtime==13.4.92" \
      "nvidia-cuda-cccl==13.3.4.3.1" \
      "nvidia-nvtx==13.4.92" \
      "nvidia-cublas==13.8.0.4"

ENV PATH="/opt/venv/bin:/opt/venv/lib/python3.12/site-packages/nvidia/cu13/bin:${PATH}"
ENV CUDAToolkit_ROOT="/opt/venv/lib/python3.12/site-packages/nvidia/cu13"

RUN ln -sf libcudart.so.13 /opt/venv/lib/python3.12/site-packages/nvidia/cu13/lib/libcudart.so && \
    ln -sf libcublas.so.13 /opt/venv/lib/python3.12/site-packages/nvidia/cu13/lib/libcublas.so && \
    ln -sf libcublasLt.so.13 /opt/venv/lib/python3.12/site-packages/nvidia/cu13/lib/libcublasLt.so && \
    ln -sfn lib /opt/venv/lib/python3.12/site-packages/nvidia/cu13/lib64 && \
    cmake --preset release \
      -DCMAKE_CUDA_COMPILER="/opt/venv/lib/python3.12/site-packages/nvidia/cu13/bin/nvcc" \
      -DCUDAToolkit_ROOT="/opt/venv/lib/python3.12/site-packages/nvidia/cu13" \
    && cmake --build build -j"$(nproc)"

FROM nvidia/cuda:13.1.2-runtime-ubuntu24.04

RUN apt-get update && apt-get install --yes --no-install-recommends \
    curl libstdc++6 \
    && rm -rf /var/lib/apt/lists/*

COPY --from=build /opt/venv/lib/python3.12/site-packages/nvidia/cu13/lib/ /usr/local/cuda/lib64/
COPY --from=build /src/build/apps/qwengine-serve /usr/local/bin/qwengine-serve
COPY --from=build /src/build/apps/qwengine-bench /usr/local/bin/qwengine-bench

ENV LD_LIBRARY_PATH="/usr/local/cuda/lib64:${LD_LIBRARY_PATH}"
WORKDIR /workspace
ENTRYPOINT ["qwengine-serve"]
