# Lettuce stage reader

Open the photo of a hydroponic tray and it tells you, pod by pod, which ones are empty, sown, sprouting, young or ready to pick. It also says which ones it is not sure about. It runs on your computer, without a graphics card, and the photos are never stored.

![The page: a tray with a ring on every pod, and how many there are of each stage](docs/img/demo.jpg)

## Try it

You need [uv](https://docs.astral.sh/uv/getting-started/installation/), Node 24 and `make`. The trained network comes with the code (4.0 MB).

```bash
git clone https://github.com/jbeleno/c1-lettuce-classifier.git
cd c1-lettuce-classifier
make demo                       # http://localhost:8000
```

It opens with four trays from machines that the network never saw. In your own photo you tap each pod, because the network reads pods but does not look for them. If port 8000 is taken, `make demo PORT=8010`.

- **Correct it.** If a pod is something else, say so in “It really is”. The history keeps both answers.
- **Take it with you.** The history downloads as CSV.
- **Without the page.** `uv run lettuce read pod.jpg` reads photos that show a single pod.

## How right it is

| Way to answer | Right | Macro-F1 |
|---|---|---|
| Always the most common stage | 36.8 % | 0.108 |
| Amount of green and size of the pod | 69.4 % | 0.671 |
| **This network** (MobileNetV3-Small, 0.9 M weights) | **91.6 %** [90.5 – 92.7] | **0.910** |
| One 30 times larger (Swin-T) | 92.4 % | 0.918 |

Measured on 17,112 pods from 95 machines, none of them on both sides. When it says it is sure, in 93 % of the pods, it is right on 94.5 % of them; in the rest, on 51 %: those are the ones with a dashed ring. The most common mistake is taking a young plant for a ready one.

With 169 photos of animals, people, things and other plants, it says that 83 % are not a pod and is sure of a stage in 9 %. The first version gave all of them a stage.

Details, by stage and by machine: [evaluation](docs/evaluation.md). What it is for and what it is not for: [model card](docs/model-card.md).

> **The first version announced 93.9 %, and part of that was memory.** It separated training and test by photo, but the same camera takes the same plants every few hours, so near copies of the test pods were in training. Separating by photo, this network gets 93.1 %; separating by machine, 91.6 %. It also described the `pod` stage as “full vegetative growth” when it is the opposite: a plug that has been sown and shows nothing yet.

## Working on it

```bash
./check.sh          # everything that has to pass: lint, types, tests, coverage and the page
make reproduce      # downloads the photos (115 MB), trains, measures and writes model and report
```

[How it is organised and why](docs/architecture.md). `make reproduce` takes about three hours on an Apple laptop, most of it on the comparison with the larger network. It writes the network, its figures, the demo trays and the evaluation page.

### If you used the first version

The code, the page and the API are new, and the trained networks of then are not read. In the API, `POST /predict` is now `POST /api/predict` and no longer takes a `model`; the answer can also be `something_else`. An old `history.sqlite` is not lost: this version adds its own tables next to `predictions`, but does not show what is in there.

## Data and licence

The photos come from [lettuce-pallets](https://huggingface.co/datasets/LibreYOLO/lettuce-pallets), by Rinat Landman, under [CC BY 4.0](https://creativecommons.org/licenses/by/4.0/): 1,501 photos with 19,721 pods marked by hand. Four of them come with the demo. The photos that are not trays are from Wikimedia Commons; the [list](src/lettuce/training/strangers.csv) has the author and licence of each one.

## Course submission

This was component C1 of Artificial Intelligence (BEINSOF52) at Universidad Surcolombiana, 2026, by **Jesús Beleño** and **Juan Forero**. What was delivered is in [`docs/exports/`](docs/exports/): the [report](docs/exports/documentation.pdf), the [slides](docs/exports/slides.pdf) and their [editable version](docs/exports/slides.pptx). They describe the code at commit [`47e7676`](https://github.com/jbeleno/c1-lettuce-classifier/tree/47e7676), with five networks and an ensemble; its [source](docs/documentation.md) says at the top what does not hold any more.
