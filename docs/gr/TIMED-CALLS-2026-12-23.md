# Times on the call graph (23 December 2026)

**Report only. Needs Python 3.12 or later** in the environment that holds the brick.

The graph of [GR2](GR2-IMPACT-2026-12-21.md) says which function may call which. It does not say what a
call costs, or that a function was asked the same thing twice. `tools/time_calls.py` runs one script and puts that on the
graph's names, for any brick:

```bash
python tools/time_calls.py BRICK --python VENV/bin/python --memory --under PACKAGE.MODULE:FUNCTION -- one_field.py
```

`one_field.py` is a small script that measures one typical input; a brick's own benchmark script works too. Nothing is
added to the brick. `VENV` holds the brick. Like `record_calls.py` it
**runs the brick's code**, and its output names functions: made with a private brick, it stays out of public places.

## What it shows

| View | Question |
|---|---|
| Done more than once | Which function got the same input and gave the same result again? Its seconds are what doing it once would save |
| Own time | Where does the time go, without the functions called? |
| In order | What ran when, and with `--memory` what was held meanwhile? What is built early and used late? |

## How to use it

1. Look at **done more than once**. Build it once and pass it on, or move the two calls together.
2. Look at **in order** with `--memory`. Move what shares an input together, and free it before the next large thing.
3. Read the code of the first few functions under **own time**. The tool cannot see a calculation that is written out
   again inside a function.
4. **Confirm without the tool**: alternate the old and the new version in fresh processes, and compare every output value.

## First use

On one brick (private, so without names), with one real field: **13% less time** (medians of 6 alternating runs, ranges
apart), 4% less peak memory, every value identical.

| Found by | What |
|---|---|
| Done more than once | three intermediate results, each built two or three times per mask: 7% of the time |
| In order, with `--memory` | build what shares them together, then free them before the next large arrays |
| Reading the code under own time | two calculations repeated inside other functions, which the tool cannot see |

**The graph alone gave nothing.** `topology.py roles` and `duplicates` found no calculation with two routes and no copied
function there, and both were right: the repeats were one function called again. That needs a run.

A second brick's own benchmark ran without any change to it and gave one small repeat, 3% of the time.

## Limits

- It does not see the same calculation in two functions or in a loop, work in other processes, or the inside of NumPy
  and pandas, whose time belongs to the caller. Generators count for the function that uses them.
- Numbers, texts, arrays, containers and dataclasses are compared by value. Any other object, a data frame for example,
  equals only itself, so a function that returns a new one is never called a repeat.
- An array or dataclass given again is not read again, so one that was changed in place counts as the same input. A
  function that returns nothing is then marked as a repeat although it is not one. Look at what it writes.
- `--under` follows one thread. Work that the function hands to other threads is left out, and its time looks like that
  of the function that waited. A warning says how many calls ran in other threads meanwhile; run without `--under` to
  see them.
- Checking for repeats makes a run several times slower; that time is taken off the seconds shown. A short function that
  gets large input is soon only timed, and the report says how many were.
- Keeping a result costs memory. A repeat is a candidate, not a fault.

It is not a gate and will not become one: times depend on the machine. A brick keeps a repeat from coming back with an
ordinary test that counts the calls.
