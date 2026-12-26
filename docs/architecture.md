# Architecture

One small network reads every pod of a tray. The same package trains it, measures it and serves it, but what
serves does not need what trains: `torch`, `pandas` and `scikit-learn` are an extra.

```mermaid
flowchart LR
    subgraph training ["lettuce.training · make reproduce"]
        D[dataset<br/>photos and boxes] --> C[crops<br/>pods and pieces without one]
        C --> F[folds<br/>whole machines] --> N[network] --> V[verdict<br/>temperature and limit]
        V --> R[report]
    end
    N -->|model.onnx| M
    V -->|model.json| M
    R -->|metrics.json| A
    subgraph serving ["lettuce · make demo"]
        M[model] --> A[api]
        A --> H[(history.sqlite)]
    end
    A <-->|/api| P[page<br/>React]
    T[lettuce read] --> M
```

| Part | What it decides |
|---|---|
| `stages.py` | The five stages, their real order and their names. The page has the same list, and a test compares them |
| `image.py`, `boxes.py` | Opens a photo safely, turns it as the camera says, cuts a pod and makes it what the network expects. Training uses this same code |
| `model.py` | Runs the network and says when it is not sure |
| `api/` | Limits what comes in, reads, and keeps the readings |
| `training/` | From the photos to the published figures, in one command |
| `frontend/src/tray` | The photo, its rings and what each one says. `trayState.ts` holds the rules, without React |
| `frontend/src/history`, `trust` | What was read, and how far to trust it |

## Decisions

- **One network, not six.** The course compared five networks and an ensemble. The larger one is
  [0.8 points better](evaluation.md) and weighs thirty times more; the small one reads a tray at once without a
  graphics card and comes with the code.
- **A sixth answer, “not a pod”.** It learns from pieces of the same photos where nobody drew a box. Without
  it, any photo at all gets a stage. It never scores below a floor, so weak signs of every stage are not a pod
  either: that is what refuses most photos from outside, at the price of one real pod in a hundred.
- **The person marks the pods.** The network reads pods, it does not look for them: the demo trays bring
  the boxes of the dataset, and in your own photo you tap them.
- **Photos are never written to disk.** The history keeps the name, a fingerprint, where the pod was and the answer.
- **One row per pod.** If its ring is moved or removed, what was read there leaves the history, unless a person
  had corrected it.
- **It only answers to this computer.** It has no users or passwords, so `lettuce serve` listens on
  `127.0.0.1` and refuses requests that come from other websites.

## What it keeps

```mermaid
erDiagram
    trays ||--o{ readings : has
    trays {
        int id
        datetime created_at
        string sha256 "fingerprint of the photo"
        string filename
        int width
        int height
    }
    readings {
        int id
        int tray_id
        float x "centre of the pod, 0 to 1"
        float y
        float box_width
        float box_height
        string model
        string label
        float confidence
        bool sure
        json probabilities
        string corrected "what the person says it was"
    }
```

SQLite by default, in `history.sqlite`. It can be PostgreSQL:
`DATABASE_URL=postgresql://… uv run --extra postgres lettuce serve`.
