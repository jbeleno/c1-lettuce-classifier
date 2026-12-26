# Evaluation

Written by `python -m lettuce.training.reproduce`. Do not edit it by hand.

## What was measured

17,112 pods in 1,254 photos from 95 machines, in five folds.
**No machine is on both sides**: a camera takes the same plants every few hours, so separating only by
photo leaves near copies of the test pods in training. The 2,609 pods whose
photo does not say the machine are left out of the measure. A pod that is refused as “not a pod” counts
as a mistake. The intervals (95 %) draw whole machines, not pods.

Data: [LibreYOLO/lettuce-pallets](https://huggingface.co/datasets/LibreYOLO/lettuce-pallets), revision `93d5508ad44f`,
CC BY 4.0. Fingerprint of the boxes: `164ab9d43af65c17`.

## Result

**Right on 91.6 % [90.5 – 92.7], macro-F1 0.910
[0.899 – 0.918].**

| Way to answer | Right | Macro-F1 |
| --- | --- | --- |
| Always the most common stage | 36.8 % | 0.108 |
| Amount of green and size of the pod | 69.4 % | 0.671 |
| This network (MobileNetV3-Small) | 91.6 % | 0.910 |
| A network 30 times larger (Swin-T) | 92.4 % | 0.918 |

- The larger network against this one: +0.8 points [+0.5 to +1.1]. Both learned from the same crops, with settings
  written down before seeing any result and never tuned: 8 passes over the data for this one
  and 5 for the larger one, which might gain something with more.
- If the folds only keep photos together, as the course version did, the same network gets
  93.1 %: +1.5 points [+0.9 to +2.0].
- From machine to machine, among those with 50 pods or more: the worst tenth is below
  84.7 %, the middle one is at 92.8 %.

## By stage

| Stage | Pods | Found | Right when it says it |
| --- | --- | --- | --- |
| Empty | 1242 | 97.7 % | 99.8 % |
| Sown | 3205 | 91.5 % | 94.7 % |
| Sprouting | 6303 | 95.6 % | 94.9 % |
| Young | 4893 | 87.9 % | 92.6 % |
| Ready | 1469 | 82.0 % | 74.2 % |

| Really ↓ / Answer → | Empty | Sown | Sprouting | Young | Ready | Not a pod |
| --- | --- | --- | --- | --- | --- | --- |
| Empty | 1213 | 0 | 0 | 0 | 0 | 29 |
| Sown | 0 | 2932 | 210 | 30 | 0 | 33 |
| Sprouting | 2 | 161 | 6027 | 81 | 0 | 32 |
| Young | 1 | 2 | 109 | 4303 | 419 | 59 |
| Ready | 0 | 1 | 5 | 233 | 1204 | 26 |

## When it says it is sure

It says so from 64.5 % of confidence, the lowest value that was right 95 % of the
time. That is 93.4 % of the pods: right on 94.5 % of them, and on
50.6 % of the rest. The confidence and the limit used for each machine were set
with the others.

| It said | It was right |
| --- | --- |
| 58.1 % | 55.4 % |
| 82.2 % | 80.8 % |
| 89.6 % | 92.7 % |
| 91.9 % | 96.7 % |
| 93.2 % | 98.0 % |
| 94.1 % | 98.6 % |
| 94.9 % | 98.5 % |
| 95.6 % | 98.5 % |
| 96.4 % | 99.0 % |
| 97.6 % | 98.1 % |

Average distance between what it says and what happens: 3.1 points.

## Photos that are not one of these pods

| Photos of | Photos | Says it is not a pod | Without the rule | Sure of a stage |
| --- | --- | --- | --- | --- |
| Other parts of the same machines | 2506 | 97.6 % | 96.7 % | 1.8 % |
| Animals | 15 | 86.7 % | 26.7 % | 0.0 % |
| Lettuces outside these machines | 40 | 72.5 % | 62.5 % | 25.0 % |
| Other plants | 82 | 73.2 % | 58.5 % | 17.1 % |
| People | 20 | 95.0 % | 85.0 % | 5.0 % |
| Things | 52 | 94.2 % | 76.9 % | 1.9 % |

The network can answer “not a pod” by itself, and a rule helps it: a photo whose best stage scores less than
that of 99 % of the real pods is not a pod either. It refuses some real ones too, and that changes the
result on the pods by -0.4 points [-0.6 to -0.3].
Its limit comes only from pods, but the rule was added after seeing the column without it.

The first row comes from the same folds. The others are free photos from Wikimedia Commons, which neither
the network nor the limit learned from; [the list](../src/lettuce/training/strangers.csv) has the author
and the licence of each one.
