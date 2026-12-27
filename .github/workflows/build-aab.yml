name: Build Android AAB

on:
  workflow_dispatch:

jobs:
  build:
    runs-on: ubuntu-24.04
    steps:
      - uses: actions/checkout@v4

      - name: Cache Buildozer
        uses: actions/cache@v4
        with:
          path: |
            ~/.buildozer
            .buildozer
          key: buildozer-${{ runner.os }}-pygame-api35-v2

      - name: Install dependencies
        run: |
          set -e
          sudo apt-get update -o Acquire::Retries=3
          sudo apt-get install -y --no-install-recommends git zip unzip openjdk-17-jdk python3-pip python3-setuptools python3-wheel
          sudo apt-get install -y --no-install-recommends autoconf automake libtool pkg-config zlib1g-dev libncurses5-dev cmake libffi-dev libssl-dev || true
          python3 -m pip install --break-system-packages --upgrade pip setuptools wheel
          python3 -m pip install --break-system-packages buildozer==1.6.0 virtualenv cython==0.29.36
          CYTHON_BIN="$(command -v cython || find / -name cython -type f -executable 2>/dev/null | head -n 1)"
          echo "CYTHON_BIN=$CYTHON_BIN"
          test -n "$CYTHON_BIN"
          sudo ln -sf "$CYTHON_BIN" /usr/local/bin/cython
          cython --version
          git --version

      - name: Build release AAB
        env:
          PATH: /usr/local/sbin:/usr/local/bin:/usr/sbin:/usr/bin:/sbin:/bin:~/.local/bin
        run: |
          rm -rf ~/.buildozer/android/platform/android-sdk/build-tools/38.0.0rc2 || true
          python3 -m buildozer android release
