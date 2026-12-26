# Model card

**What it is.** A MobileNetV3-Small (0.9 M weights) that had already learned ImageNet and was adjusted with pods of lettuce. It looks at one pod, at 192 × 192 pixels, and answers with one of the five stages or “not a pod”. Version of the figures: [evaluation](evaluation.md).

| Stage | Name in the data | What it looks like |
|---|---|---|
| Empty | `empty_pod` | A closed lid or an empty basket |
| Sown | `pod` | A plug of substrate with nothing showing yet |
| Sprouting | `germination` | The first small leaves |
| Young | `young` | Open leaves, with the tray still visible around them |
| Ready | `Ready` | A full head that hides its pod |

## What it is for

Counting how a tray is doing and deciding which pods to look at first, with cameras like the ones it learned from.

## What it is not for

- **Harvesting on its own.** Of every ten pods it calls ready, about seven are; most of the others are young plants.
- **Finding the pods.** A person marks them, or something else that detects them.
- **Judging health, pests, weight or variety.** Nothing in the data talks about that.

## Data

[lettuce-pallets](https://huggingface.co/datasets/LibreYOLO/lettuce-pallets) (Rinat Landman, CC BY 4.0), 1,501 photos and 19,721 pods. The sixth answer learns from 2,506 pieces of those photos where nobody marked anything.

- They are all home growing machines of one kind, with a fisheye lens and blue or purple light. A field, a greenhouse or a phone photo from above is something else, and has not been measured.
- Some marked plants are herbs or flowers, not lettuce. Nobody has reviewed the labels again.
- 247 photos do not say which machine took them, so they are left out of the measure, though they do take part in the published network.
- 17 machines have one kind of name until 12 December 2021 and 78 have another from the next day. If some were renamed, the same machine could be on both sides, and the figure would be slightly high.

## How far to trust it

- It does not do equally well on every machine: in the worst tenth of those with 50 pods or more, it is right on less than 85 % of them.
- Its confidence is adjusted with machines it did not see, and is off by 3.1 points on average. On other cameras it can be further off.
- **A photo of something else** usually gets “not a pod”: 83 % of 169 photos of animals, people, things and other plants. In 9 % it is sure of a stage, nearly always with another plant. With lettuces outside these machines it is sure of a stage in one of four, and nobody has checked whether it is the right one.
