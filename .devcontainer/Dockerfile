FROM ubuntu:24.04

ENV DEBIAN_FRONTEND=noninteractive

# Install open-source ASIC DV toolchain (Verilator, Icarus Verilog, Yosys, Z3) + Python/cocotb
RUN apt-get update && apt-get install -y --no-install-recommends \
    build-essential \
    ca-certificates \
    curl \
    git \
    gtkwave \
    iverilog \
    make \
    python3 \
    python3-dev \
    python3-pip \
    python3-venv \
    verilator \
    yosys \
    z3 \
    && rm -rf /var/lib/apt/lists/*

# Install SymbiYosys (sby) from YosysHQ source
RUN git clone --depth 1 https://github.com/YosysHQ/sby.git /tmp/sby \
    && make -C /tmp/sby install \
    && rm -rf /tmp/sby

# Install Python verification dependencies + Astral uv (for uvx naja-scope)
RUN pip3 install --no-cache-dir --break-system-packages \
    "cocotb>=1.9,<2.0" \
    pytest \
    click \
    && curl -LsSf https://astral.sh/uv/install.sh | env UV_INSTALL_DIR=/usr/local/bin sh

WORKDIR /workspace
CMD ["/bin/bash"]
