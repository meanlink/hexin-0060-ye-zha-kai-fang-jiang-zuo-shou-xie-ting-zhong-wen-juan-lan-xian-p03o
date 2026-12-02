from sklearn.pipeline import make_pipeline
from sklearn.preprocessing import StandardScaler
from sklearn.svm import LinearSVC


def signals(record):
    top,bottom=record["top_shift"],record["bottom_shift"]
    return [record["edge_count"],record["interruption_pct"],abs(top-bottom),abs(top+bottom)/2]


def infer(library,slices):
    model=make_pipeline(StandardScaler(),LinearSVC(C=2,random_state=60))
    model.fit([signals(r) for r in library],[r["label"] for r in library])
    x=[signals(r) for r in slices]
    labels=model.predict(x)
    margins=model.decision_function(x)
    return zip(labels,margins.max(axis=1),strict=True)
