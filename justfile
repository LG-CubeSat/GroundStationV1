build:
    mkdir -p build
    cp ./slop/joi.jpg ./build
    cp ./slop/john.jpg ./build
    cmake -S . -B build \
      -DOPENSSL_ROOT_DIR="$(brew --prefix openssl@3)" \
      -DOPENSSL_USE_STATIC_LIBS=ON \
      -DCURL_USE_LIBSSH2=OFF \
      -DCURL_USE_LIBSSH=OFF \
      -DCURL_DISABLE_LDAP=ON \
      -DCURL_USE_LIBPSL=OFF
    cmake --build build

ssdv-sim image="slop/joi.jpg" callsign="TEST" image_id="1" interval="0.02":
    cmake --build build --target SSDV
    cc -std=c11 -Ilib/SSDV slop/ssdv_encoder.c build/libSSDV.a -o build/GroundStationSSDVEncoder
    ./build/GroundStationSSDVEncoder -e -c "{{callsign}}" -i "{{image_id}}" -l 214 "{{image}}" build/ssdv-sim.ssdv
    python3 tests/send_ssdv_sim.py --interval "{{interval}}" build/ssdv-sim.ssdv

test:
    socat -d -d pty,rawer,link=/tmp/gs-tx pty,rawer,link=/tmp/gs-rx &
    until [ -e /tmp/gs-rx ]; do sleep 0.1; done
    E22_UART_DEVICE=/tmp/gs-rx ./build/GSMain &
    ./build/GSEyecandy &
    ./build/GSBackup &
    python3 tests/test_groundstation.py --port /tmp/gs-tx --count 0 &

stop:
    pkill GSMain || test $? -eq 1
    pkill GSEyecandy || test $? -eq 1
    pkill GSBackup || test $? -eq 1
    pkill socat || test $? -eq 1
