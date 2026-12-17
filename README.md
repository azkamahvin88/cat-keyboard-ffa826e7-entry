# Deny Everything: The Cat on the Keyboard

One picture-book frame: an orange tabby sits **on** a huge computer keyboard,
one paw still pressing a giant red **ENTER** key. The screen behind it is
full of keyboard-mash gibberish (`QWERTY… ASDFGH… ZXCVBN…`) stamped **SENT**,
an envelope already flying away — while the cat raises its other paw
palm-out, halo tilted, sweat drop flying, wide innocent eyes insisting it
wasn't me.

Built for the make.fun competition
`u-jackxyz72-deny-everything-the-cat-on-the-keyboard-ffa826e7`.
See [STUDY.md](STUDY.md) for the 30-concept study behind this frame.

## Run

Pure Python 3 standard library — no dependencies. The PNG is encoded by hand
(`zlib` + `struct`) from a small raster canvas drawn at 2× and downsampled.

```sh
python3 main.py                      # writes /output/entry.png
OUTPUT_PATH=/tmp/entry.png python3 main.py
```

Output: a single 1024×1024 PNG, well under 1 MiB.

## License

MIT — see [LICENSE](LICENSE).
