"""Editable diagrams.net source matching the ML subsystem PNG."""

import xml.etree.ElementTree as ET
from pathlib import Path


def generate_drawio_xml():
    root = ET.Element(
        "mxfile",
        host="app.diagrams.net",
        agent="architecture-revision",
        version="22.0.0",
        type="device",
        modified="2026-12-11T00:00:00.000Z",
        etag="ml-arch",
    )
    diagram = ET.SubElement(
        root,
        "diagram",
        name="ML-Subsystem-Architecture",
        id="ml_arch",
        compressed="false",
    )
    model = ET.SubElement(
        diagram,
        "mxGraphModel",
        dx="1400",
        dy="900",
        grid="1",
        gridSize="10",
        guides="1",
        tooltips="1",
        connect="1",
        arrows="1",
        fold="1",
        page="1",
        pageScale="1",
        pageWidth="1360",
        pageHeight="820",
        math="0",
        shadow="0",
    )
    graph = ET.SubElement(model, "root")
    ET.SubElement(graph, "mxCell", id="0")
    ET.SubElement(graph, "mxCell", id="1", parent="0")

    def cell(cid, value, style, x, y, w, h, parent="1"):
        node = ET.SubElement(
            graph,
            "mxCell",
            id=cid,
            value=value,
            style=style,
            vertex="1",
            parent=parent,
        )
        ET.SubElement(
            node,
            "mxGeometry",
            x=str(x),
            y=str(y),
            width=str(w),
            height=str(h),
            **{"as": "geometry"},
        )

    def edge(cid, source, target, style, value=""):
        node = ET.SubElement(
            graph,
            "mxCell",
            id=cid,
            value=value,
            style=style,
            edge="1",
            source=source,
            target=target,
            parent="1",
        )
        ET.SubElement(node, "mxGeometry", relative="1", **{"as": "geometry"})

    lane_train = (
        "swimlane;whiteSpace=wrap;html=1;fillColor=#F4F7FA;strokeColor=#4A6FA5;"
        "fontColor=#1D39C4;fontStyle=1;fontSize=14;rounded=1;arcSize=6;"
        "startSize=36;horizontal=1;"
    )
    lane_mlflow = (
        "swimlane;whiteSpace=wrap;html=1;fillColor=#FFFBF0;strokeColor=#D48806;"
        "fontColor=#D46B08;fontStyle=1;fontSize=14;rounded=1;arcSize=6;startSize=36;"
    )
    lane_contract = (
        "swimlane;whiteSpace=wrap;html=1;fillColor=#F9F0FF;strokeColor=#722ED1;"
        "fontColor=#531DAB;fontStyle=1;fontSize=14;rounded=1;arcSize=6;startSize=36;"
    )
    lane_infer = (
        "swimlane;whiteSpace=wrap;html=1;fillColor=#F6FFED;strokeColor=#4C8C4A;"
        "fontColor=#237804;fontStyle=1;fontSize=14;rounded=1;arcSize=6;startSize=36;"
    )
    box = (
        "rounded=1;whiteSpace=wrap;html=1;fillColor=#FFFFFF;strokeColor=#D9D9D9;"
        "fontColor=#262626;fontSize=12;spacing=6;arcSize=10;"
    )
    box_hi = (
        "rounded=1;whiteSpace=wrap;html=1;fillColor=#E6F7FF;strokeColor=#1890FF;"
        "fontColor=#262626;fontSize=12;spacing=6;arcSize=10;"
    )
    box_gold = (
        "rounded=1;whiteSpace=wrap;html=1;fillColor=#FFF7E6;strokeColor=#FFBB96;"
        "fontColor=#D4380D;fontSize=12;spacing=6;arcSize=8;"
    )
    box_contract = (
        "rounded=1;whiteSpace=wrap;html=1;fillColor=#FFFFFF;strokeColor=#722ED1;"
        "fontColor=#262626;fontSize=12;spacing=6;arcSize=10;"
    )
    box_green = (
        "rounded=1;whiteSpace=wrap;html=1;fillColor=#F6FFED;strokeColor=#52C41A;"
        "fontColor=#262626;fontSize=12;spacing=6;arcSize=10;"
    )
    arr = (
        "edgeStyle=orthogonalEdgeStyle;rounded=1;html=1;strokeColor=#1890FF;"
        "strokeWidth=2;endArrow=block;endFill=1;exitX=1;exitY=0.5;exitDx=0;"
        "exitDy=0;entryX=0;entryY=0.5;entryDx=0;entryDy=0;"
    )
    arr_orange = (
        "edgeStyle=orthogonalEdgeStyle;rounded=1;html=1;strokeColor=#D48806;"
        "strokeWidth=2;dashed=1;endArrow=block;endFill=1;fontColor=#D46B08;"
        "fontStyle=1;fontSize=11;"
    )
    arr_purple = (
        "edgeStyle=orthogonalEdgeStyle;rounded=1;html=1;strokeColor=#722ED1;"
        "strokeWidth=2;endArrow=block;endFill=1;fontColor=#531DAB;fontStyle=1;"
        "fontSize=11;"
    )
    arr_green = (
        "edgeStyle=orthogonalEdgeStyle;rounded=1;html=1;strokeColor=#237804;"
        "strokeWidth=2;endArrow=block;endFill=1;fontColor=#237804;fontStyle=1;"
        "fontSize=11;"
    )

    # Coordinates follow the matplotlib PNG (training top, contract middle,
    # inference bottom; inner boxes parented to their lane).
    cell("train", "OFFLINE TRAINING", lane_train, 20, 20, 860, 250)
    cell(
        "t1",
        "<b>Silver snapshot</b><br>"
        "<font color='#595959'>fleet_features<br>Iceberg read</font>",
        box,
        20,
        52,
        185,
        170,
        parent="train",
    )
    cell(
        "t2",
        "<b>Chronological<br>row split</b><br>"
        "<font color='#595959'>per AGV, before<br>any window</font>",
        box,
        225,
        52,
        185,
        170,
        parent="train",
    )
    cell(
        "t3",
        "<b>Fit scaler</b><br>"
        "<font color='#595959'>training rows<br>only</font>",
        box_hi,
        430,
        52,
        185,
        170,
        parent="train",
    )
    cell(
        "t4",
        "<b>GRU autoencoder</b><br>"
        "<font color='#595959'>MSE, Adam,<br>early stopping</font>",
        box_hi,
        635,
        52,
        205,
        170,
        parent="train",
    )
    edge("e1", "t1", "t2", arr)
    edge("e2", "t2", "t3", arr)
    edge("e3h", "t3", "t4", arr)

    cell("mlflow", "MLFLOW CONTROL PLANE", lane_mlflow, 900, 20, 430, 250)
    cell(
        "m1",
        "<b>Experiment tracking</b><br>"
        "<font color='#595959'>parameters and metrics of the run</font>",
        box_gold,
        20,
        50,
        390,
        52,
        parent="mlflow",
    )
    cell(
        "m2",
        "<b>Model Registry</b><br>"
        "<font color='#595959'>promoted production version</font>",
        box_gold,
        20,
        112,
        390,
        52,
        parent="mlflow",
    )
    cell(
        "m3",
        "<font color='#595959'>Fitted scaler and training_metadata.json</font>",
        box_gold,
        20,
        174,
        390,
        48,
        parent="mlflow",
    )
    edge("epub", "t4", "m2", arr_orange, "publish")

    cell(
        "contract",
        "SHARED CONTRACT    ml-common     (imported by training and by Spark)",
        lane_contract,
        20,
        290,
        1310,
        220,
    )
    cell(
        "c1",
        "<b>Feature order</b><br>"
        "<font color='#595959'>ml: true channels,<br>record validation</font>",
        box_contract,
        20,
        50,
        400,
        110,
        parent="contract",
    )
    cell(
        "c2",
        "<b>slice_windows</b><br>"
        "<font color='#595959'>per-vehicle windows,<br>gap and order rule</font>",
        box_contract,
        450,
        50,
        410,
        110,
        parent="contract",
    )
    cell(
        "c3",
        "<b>scale_windows</b><br>"
        "<font color='#595959'>apply the fitted scaler;<br>no statistics stored here</font>",
        box_contract,
        890,
        50,
        400,
        110,
        parent="contract",
    )
    cell(
        "cnote",
        "<font color='#595959'>build_windows (batch) and StreamingWindowBuffer "
        "(stream) both call slice_windows then scale_windows. Fitted mean and "
        "variance travel with the MLflow run.</font>",
        "text;html=1;align=center;verticalAlign=middle;fontSize=11;"
        "fontColor=#595959;strokeColor=none;fillColor=none;",
        20,
        168,
        1270,
        36,
        parent="contract",
    )
    edge("ec12", "c1", "c2", arr_purple)
    edge("ec23", "c2", "c3", arr_purple)
    edge("e3", "t3", "c2", arr_purple, "cut and scale each split")
    edge("e4", "c3", "t4", arr_purple)

    cell(
        "infer",
        "ONLINE INFERENCE    Spark Structured Streaming",
        lane_infer,
        20,
        530,
        1310,
        260,
    )
    cell(
        "i1",
        "<b>fleet-features</b><br>"
        "<font color='#595959'>Redpanda micro-batches</font>",
        box,
        20,
        70,
        400,
        140,
        parent="infer",
    )
    cell(
        "i2",
        "<b>GRU reconstruction</b><br>"
        "<font color='#595959'>score and channel<br>contribution</font>",
        box_green,
        450,
        70,
        410,
        140,
        parent="infer",
    )
    cell(
        "i3",
        "<b>fleet-anomalies</b><br>"
        "<font color='#595959'>normal / suspicious<br>/ anomaly</font>",
        box,
        890,
        70,
        400,
        140,
        parent="infer",
    )
    edge("ei3", "i2", "i3", arr_green)
    edge("ei1", "i1", "c2", arr_green, "cut and scale live windows")
    edge("ei2", "c3", "i2", arr_green)
    edge("eload", "m3", "c3", arr_orange, "load promoted scaler")
    edge("eload2", "m2", "i2", arr_orange, "load promoted model")

    path = "figures/ml-subsystem-architecture.drawio"
    tree = ET.ElementTree(root)
    tree.write(path, encoding="utf-8", xml_declaration=True)
    raw = Path(path).read_bytes()
    raw = raw.replace(
        b"<?xml version='1.0' encoding='utf-8'?>",
        b'<?xml version="1.0" encoding="UTF-8"?>',
        1,
    )
    Path(path).write_bytes(raw)
    print("Wrote", path)


if __name__ == "__main__":
    generate_drawio_xml()
