# app/training/label_builder.py

def build_labels(df):
    df = df.copy()

    df["future_close"] = df["Close"].shift(-1)
    df["label"] = (df["future_close"] > df["Close"]).astype(int)

    df = df.dropna()
    return df
