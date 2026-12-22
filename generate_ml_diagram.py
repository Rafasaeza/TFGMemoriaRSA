"""Architecture diagram of the machine learning subsystem.

Design-level view: offline training, the shared ml-common contract,
the MLflow control plane, and Spark streaming inference.
"""

import matplotlib.pyplot as plt
from matplotlib.patches import FancyBboxPatch, FancyArrowPatch


def create_ml_architecture_diagram():
    fig, ax = plt.subplots(figsize=(13.4, 8.4), dpi=220)
    ax.set_xlim(0, 13.4)
    ax.set_ylim(0, 8.4)
    ax.axis("off")
    fig.patch.set_facecolor("#FFFFFF")

    c_text = "#1F1F1F"
    c_muted = "#595959"

    def rounded(x, y, w, h, face, edge, lw=1.4, radius=0.08, ls="-"):
        patch = FancyBboxPatch(
            (x, y),
            w,
            h,
            boxstyle=f"round,pad=0.012,rounding_size={radius}",
            facecolor=face,
            edgecolor=edge,
            linewidth=lw,
            linestyle=ls,
            zorder=2,
        )
        ax.add_patch(patch)

    def label(x, y, text, size, weight="regular", color=c_text, ha="center", va="center"):
        ax.text(
            x,
            y,
            text,
            fontsize=size,
            fontweight=weight,
            color=color,
            ha=ha,
            va=va,
            zorder=5,
            linespacing=1.25,
        )

    def arrow(x1, y1, x2, y2, color, lw=1.6, ls="-"):
        ax.add_patch(
            FancyArrowPatch(
                (x1, y1),
                (x2, y2),
                arrowstyle="-|>",
                mutation_scale=11,
                linewidth=lw,
                linestyle=ls,
                color=color,
                zorder=4,
                shrinkA=0,
                shrinkB=0,
            )
        )

    # --- Offline training -------------------------------------------------
    rounded(0.2, 5.55, 8.55, 2.6, "#F4F7FA", "#4A6FA5", lw=1.8, radius=0.12)
    label(0.4, 7.9, "OFFLINE TRAINING", 11, "bold", "#1D39C4", ha="left")

    train = [
        (0.4, "Silver snapshot", "fleet_features\nIceberg read", False),
        (2.45, "Chronological\nrow split", "per AGV, before\nany window", False),
        (4.5, "Fit scaler", "training rows\nonly", True),
        (6.55, "GRU autoencoder", "MSE, Adam,\nearly stopping", True),
    ]
    for x, title, body, hi in train:
        face = "#E6F7FF" if hi else "#FFFFFF"
        edge = "#1890FF" if hi else "#D9D9D9"
        rounded(x, 5.85, 1.9, 1.55, face, edge, lw=1.2, radius=0.08)
        label(x + 0.95, 6.95, title, 8.5, "bold")
        label(x + 0.95, 6.35, body, 7, color=c_muted)

    for x in (2.3, 4.35):
        arrow(x, 6.62, x + 0.15, 6.62, "#1890FF", lw=1.5)
    arrow(6.4, 6.62, 6.55, 6.62, "#1890FF", lw=1.5)

    # --- MLflow control plane ---------------------------------------------
    rounded(8.95, 5.55, 4.25, 2.6, "#FFFBF0", "#D48806", lw=1.8, radius=0.12)
    label(9.15, 7.9, "MLFLOW CONTROL PLANE", 11, "bold", "#D46B08", ha="left")

    rounded(9.15, 7.05, 3.85, 0.65, "#FFF7E6", "#FFBB96", lw=1.15, radius=0.06)
    label(11.07, 7.48, "Experiment tracking", 8, "bold", "#D4380D")
    label(11.07, 7.22, "parameters and metrics of the run", 7, color=c_muted)

    rounded(9.15, 6.28, 3.85, 0.65, "#FFF7E6", "#FFBB96", lw=1.15, radius=0.06)
    label(11.07, 6.71, "Model Registry", 8, "bold", "#D4380D")
    label(11.07, 6.45, "promoted production version", 7, color=c_muted)

    rounded(9.15, 5.72, 3.85, 0.48, "#FFF7E6", "#FFBB96", lw=1.0, radius=0.05)
    label(11.07, 5.96, "Fitted scaler and training_metadata.json", 7, color=c_muted)

    arrow(8.45, 6.62, 8.95, 6.55, "#D48806", lw=1.6, ls="--")
    label(8.55, 6.95, "publish", 7, "bold", "#D46B08")

    # --- Shared contract --------------------------------------------------
    rounded(0.2, 3.15, 13.0, 2.15, "#F9F0FF", "#722ED1", lw=1.8, radius=0.1)
    label(
        0.4,
        5.05,
        "SHARED CONTRACT    ml-common     (imported by training and by Spark)",
        10,
        "bold",
        "#531DAB",
        ha="left",
    )

    shared = [
        (0.4, "Feature order", "ml: true channels,\nrecord validation"),
        (4.55, "slice_windows", "per-vehicle windows,\ngap and order rule"),
        (8.7, "scale_windows", "apply the fitted scaler;\nno statistics stored here"),
    ]
    for x, title, body in shared:
        rounded(x, 3.7, 3.9, 1.15, "#FFFFFF", "#722ED1", lw=1.15, radius=0.08)
        label(x + 1.95, 4.5, title, 8.5, "bold")
        label(x + 1.95, 4.05, body, 7, color=c_muted)

    label(
        6.7,
        3.38,
        "build_windows (batch) and StreamingWindowBuffer (stream) both call "
        "slice_windows then scale_windows. Fitted mean and variance travel with the MLflow run.",
        7,
        color=c_muted,
    )

    arrow(4.3, 4.27, 4.55, 4.27, "#722ED1", lw=1.4)
    arrow(8.45, 4.27, 8.7, 4.27, "#722ED1", lw=1.4)
    arrow(5.45, 5.85, 6.5, 4.85, "#722ED1", lw=1.5)
    label(3.35, 5.42, "cut and scale each split", 7, "bold", "#722ED1", ha="left")
    arrow(8.7, 4.85, 7.5, 5.85, "#722ED1", lw=1.5)

    # --- Online inference -------------------------------------------------
    rounded(0.2, 0.2, 13.0, 2.7, "#F6FFED", "#4C8C4A", lw=1.8, radius=0.12)
    label(
        0.4,
        2.62,
        "ONLINE INFERENCE    Spark Structured Streaming",
        11,
        "bold",
        "#237804",
        ha="left",
    )

    infer = [
        (0.4, "fleet-features", "Redpanda micro-batches", False),
        (4.55, "GRU reconstruction", "score and channel\ncontribution", True),
        (8.7, "fleet-anomalies", "normal / suspicious\n/ anomaly", False),
    ]
    for x, title, body, hi in infer:
        face = "#F6FFED" if hi else "#FFFFFF"
        edge = "#52C41A" if hi else "#D9D9D9"
        rounded(x, 0.5, 3.9, 1.45, face, edge, lw=1.15, radius=0.08)
        label(x + 1.95, 1.5, title, 8.5, "bold")
        label(x + 1.95, 0.98, body, 7, color=c_muted)

    arrow(8.45, 1.22, 8.7, 1.22, "#237804", lw=1.5)
    arrow(2.35, 1.95, 6.5, 3.7, "#237804", lw=1.5)
    label(0.45, 2.22, "cut and scale live windows", 7, "bold", "#237804", ha="left")
    arrow(8.7, 3.7, 6.5, 1.95, "#237804", lw=1.5)

    arrow(10.65, 5.72, 10.65, 4.85, "#D48806", lw=1.6, ls="--")
    label(10.8, 5.22, "load promoted scaler", 7, "bold", "#D46B08", ha="left")
    arrow(11.07, 5.72, 6.5, 1.95, "#D48806", lw=1.3, ls="--")
    label(8.9, 2.22, "load promoted model", 7, "bold", "#D46B08", ha="left")

    plt.tight_layout(pad=0.15)
    fig.savefig(
        "figures/ml-subsystem-architecture.drawio.png",
        dpi=220,
        bbox_inches="tight",
        facecolor="white",
    )
    plt.close()
    print("Wrote figures/ml-subsystem-architecture.drawio.png")


if __name__ == "__main__":
    create_ml_architecture_diagram()
