# LilyGO T-Display-S3 Pro touchscreen

Copy [tft_touch.py](tft_touch.py) to the board from the repository root.

```sh
mpremote connect /dev/ttyACM0 fs cp examples/configs/t-display-s3-pro/tft_touch.py :
```

Use the same rotation as the display. Rotation 1 is 480 × 222 landscape.
The top left pixel is (0, 0). Stop the example with Ctrl-C.

```python
from time import sleep_ms
from tft_touch import Touch

touch = Touch(rotation=1)
while True:
    point = touch.read()
    if point is not None:
        print(point)
    sleep_ms(15)
```

`read()` returns the first contact as an `(x, y)` tuple or `None` when
released. Change `touch.rotation` when rotating the display. Rotations
0 and 2 use 222 × 480 pixels. Rotations 1 and 3 use 480 × 222 pixels.

The CST226SE shares I²C address space with the other onboard sensors.
The driver uses address `0x5A`, SDA on GPIO5, SCL on GPIO6 and reset on
GPIO13. Pass `i2c=bus` to reuse an existing bus. Pass `reset=False` to
skip the hardware reset if the controller is already running.

See LilyGO's [touch example](https://github.com/Xinyuan-LilyGO/T-Display-S3-Pro/blob/master/examples/CapacitiveTouch/CapacitiveTouch.ino)
and [CST226SE report decoder](https://github.com/Xinyuan-LilyGO/T-Display-S3-Pro/blob/master/lib/SensorLib/src/touch/TouchClassCST226.cpp).
