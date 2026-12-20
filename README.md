# Caught Red-Handed: The Guilty Cat

![make.fun bounty](https://make.fun/badge/u-vinzsenzo-caught-red-handed-the-guilty-cat-c8f68b0d.svg)
![rank](https://make.fun/badge/u-vinzsenzo-caught-red-handed-the-guilty-cat-c8f68b0d/Zikri167/makefun-guilty-cat-c8f68b0d-v2/rank.svg)
![reward](https://make.fun/badge/u-vinzsenzo-caught-red-handed-the-guilty-cat-c8f68b0d/Zikri167/makefun-guilty-cat-c8f68b0d-v2/reward.svg)

Entry for the make.fun bounty
[Caught Red-Handed: The Guilty Cat](https://make.fun/bounty/u-vinzsenzo-caught-red-handed-the-guilty-cat-c8f68b0d).

## The picture

A huge orange tabby sits beside a toppled teal coffee mug, insisting
"IT ATTACKED ME!" in a speech bubble. The evidence says otherwise:
one paw is still clamped on the mug's handle with coffee dripping off
it, the other paw is thrown up in a "not me" gesture, and its pupils
are slammed into a hard side-eye away from the crime scene. Airplane
ears, raised worried brows, a clenched-teeth grimace, flying sweat
drops, blush, and coffee splatter on its cheek and chest complete the
denial. The mug lies on its side with its handle loop standing clear
above the body, its open mouth pouring coffee into a big glossy
puddle, a readable COFFEE label on its band, coffee beans scattered,
and a little trail of coffee paw prints sneaking away across the
floorboards.

## How it is made

`main.py` is pure Python 3 standard library, fully offline and
deterministic. It rasterises the scene with its own shape primitives
(ellipses, polygons, thick round-capped strokes, and hand-drawn
rounded letterforms) at twice the output size, box-downsamples for
clean anti-aliased outlines, and encodes the PNG by hand with `zlib`.

## Run

```sh
python3 main.py
```

Writes a 1024x1024 PNG to `/output/entry.png`, falling back to
`./entry.png` when `/output` is not writable.

## License

MIT — see [LICENSE](LICENSE).
