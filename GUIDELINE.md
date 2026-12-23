# Labelling guideline: gas cylinders

One class: `0 gas_cylinder`. Numbers in brackets are example photos.

## What counts

A refillable bottle that holds gas under pressure: propane and camping bottles, tall industrial cylinders, breathing-air and diving bottles. Label it in any condition: full, empty, rusty (16), burst (01), standing or lying (04).

## What to ignore

| Object | Why |
|---|---|
| Fire extinguisher | Wasteer lists it as its own item |
| Spray can, single-use cartridge | Small and common in waste. Open question for Wasteer |
| Drum, barrel, bucket (18, 25, 30) | Flat lid, no valve |
| Pipe, post (21, 22, 23) | No valve |
| Fixed tank, picture or logo of a cylinder (12) | Does not arrive in a load |

## How to draw the box

1. Tight around the visible part. Do not guess the hidden part.
2. Include the valve with its cap or hand wheel (14), the collar and the foot ring. Leave out hoses, regulators, straps, tags, flames (27) and shadows.
3. One box per cylinder, also in a group. Boxes may overlap (15).
4. If a chain, branch or mesh crosses it, draw one box around all visible parts (03, 14, 29).
5. If the photo cuts it off, the box ends at the photo edge (15, 20).
6. In deep shadow, brighten the photo. The body is wider than the collar (20, 26).

## When you are not sure

1. **Can I tell it is a cylinder without guessing?** Look for a rounded shoulder, valve, collar, foot ring or clear body. If not, no box: red patches in the bushes (02), round ends in the dog house (07).
2. **Is the shorter side of the box at least 10 pixels?** If not, no box. The red bottle far away is just big enough (02).
3. **Can I separate every cylinder in the group?** If not, leave the photo out of the dataset.

If only the top shows but question 1 is a yes, label it (03).

## Photos without cylinders

They get an empty label file. Zoom in first: photo 07 looked empty and has two cylinders.

## Before you finish

- Look at every photo again at full size with its boxes drawn on it.
- Write down hard decisions, and add a rule here if one can happen again.
- Run `python validate_dataset.py`. It must show 0 errors.
