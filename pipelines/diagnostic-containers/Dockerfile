# One image per edition, to diagnose DaVinci Resolve on Linux without touching the host's own install.
# Built by build.sh from .deb files it made from the vendor's installer. The result holds Resolve: keep it
# on the machine that built it (no push, no registry).
FROM debian:trixie-slim

# Resolve's runtime needs (the last five were needed on a fresh Debian 13 host), the regression suite's tools
# and the community MCP server's (Python + Node)
RUN set -eux; apt-get update; \
    DEBIAN_FRONTEND=noninteractive apt-get install -y --no-install-recommends \
      ca-certificates git procps pciutils usbutils xvfb xauth x11-utils xdotool ffmpeg espeak-ng \
      fontconfig fonts-open-sans fonts-dejavu-core python3 python3-venv nodejs npm \
      libglu1-mesa libgl1 libegl1 libopengl0 libusb-1.0-0 libnss3 libxkbcommon-x11-0 libxrandr2 libxi6 libxtst6 \
      libxcomposite1 libxdamage1 libxcursor1 libxinerama1 libfreetype6 librsvg2-2 libgomp1 libfuse2t64 \
      libxcb-xinerama0 libxcb-cursor0 libxcb-icccm4 libxcb-keysyms1 libxcb-xinput0 libmtdev1t64 libasound2-data libasound2-plugins ocl-icd-libopencl1 clinfo; \
    apt-get clean; rm -rf /var/lib/apt/lists/*

# mounted for this step only, so the packages do not stay in a layer next to what they install
RUN --mount=type=bind,source=debs,target=/tmp/debs \
    set -eux; apt-get update; \
    DEBIAN_FRONTEND=noninteractive apt-get install -y --no-install-recommends /tmp/debs/*.deb; \
    apt-get clean; rm -rf /var/lib/apt/lists/*

# the display plugin Qt loads at start is not in the binary's own ldd: without its libraries Resolve exits at once, code 0
RUN set -eu; missing="$(for f in /opt/resolve/bin/resolve /opt/resolve/libs/plugins/platforms/*.so; do ldd "$f"; done | grep 'not found' | sort -u || true)"; \
    if [ -n "$missing" ]; then echo "missing libraries:"; echo "$missing"; exit 1; fi

# community MCP server, pinned to a tag AND the commit that tag named when this was written
ARG MCP_TAG=v5.14.38
ARG MCP_COMMIT=e49b535827eeaf60b5866f2916106b7ed594ec25
RUN set -eux; \
    git clone -q --depth 1 --branch "$MCP_TAG" https://github.com/samuelgursky/davinci-resolve-mcp.git /opt/davinci-resolve-mcp; \
    cd /opt/davinci-resolve-mcp; test "$(git rev-parse HEAD)" = "$MCP_COMMIT"
COPY repo/pipelines/mcp-benchmark/patches/ /tmp/patches/
RUN set -eux; cd /opt/davinci-resolve-mcp; git apply /tmp/patches/*.patch; \
    python3 -m venv venv; venv/bin/pip install --no-cache-dir -q -r requirements.txt numpy pillow; \
    npm ci --omit=dev --no-audit --no-fund; npm cache clean --force

# the checkout is root's and the tests run as another user: let them ask git which tag it is
RUN set -eux; useradd -m -u 1000 -s /bin/bash resolve; install -d -o resolve -g resolve /home/resolve/Videos; \
    git config --system --add safe.directory /opt/davinci-resolve-mcp
# Studio's required Extras packages (see build.sh): without them and without network, resolve -nogui exits
# a few seconds after starting. Empty for the free edition.
COPY extras/ /opt/resolve/Extras/
# there is no sound card here, and without an audio device a render that has audio stays at 0 %;
# the community server writes its log inside its own checkout
RUN printf 'pcm.!default { type null }\n' > /etc/asound.conf; chown -R resolve:resolve /opt/davinci-resolve-mcp/logs
# a desktop Debian has this; with it Studio lists .py scripts under Workspace > Scripts (free does not, with or without)
RUN set -eux; apt-get update; DEBIAN_FRONTEND=noninteractive apt-get install -y --no-install-recommends libpython3.13; \
    apt-get clean; rm -rf /var/lib/apt/lists/*
# the font one of the community subtitle presets needs (a renamed Noto, see compat_font.py)
COPY repo/pipelines/diagnostic/compat_font.py /tmp/compat_font.py
RUN set -eux; apt-get update; \
    DEBIAN_FRONTEND=noninteractive apt-get install -y --no-install-recommends fonts-noto-extra python3-fonttools; \
    install -d /usr/share/fonts/truetype/resolve-compat; \
    python3 /tmp/compat_font.py /usr/share/fonts/truetype/noto/NotoSans-Black.ttf /usr/share/fonts/truetype/resolve-compat/SegoeUI-Black-compat.ttf; \
    apt-get purge -y fonts-noto-extra python3-fonttools; apt-get autoremove -y; fc-cache -f; \
    apt-get clean; rm -rf /var/lib/apt/lists/* /tmp/compat_font.py
# last, because it changes most often
COPY --chown=resolve:resolve repo/pipelines/ /opt/resolve-linux/pipelines/

ENV RESOLVE_MCP_COMMUNITY_REPO=/opt/davinci-resolve-mcp \
    DAVINCI_RESOLVE_MCP_UPDATE_MODE=never
USER resolve
WORKDIR /opt/resolve-linux/pipelines
CMD ["sleep", "infinity"]
