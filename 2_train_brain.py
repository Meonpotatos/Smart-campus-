import json
from collections import defaultdict
import pandas as pd
import torch
import torch.nn as nn
from sklearn.preprocessing import StandardScaler
import joblib

df = pd.read_csv("campus_training.csv")

FEATURES = [
    "room_type_id", "hour", "scheduled_class",
    "class_occupancy", "campus_occupancy", "temp_c", "humidity"
]
X = df[FEATURES].values
y = df["expected_kwh"].values.reshape(-1, 1)

scaler = StandardScaler()
X_scaled = scaler.fit_transform(X)
joblib.dump(scaler, "feature_scaler.pkl")

X_tensor = torch.tensor(X_scaled, dtype=torch.float32)
y_tensor = torch.tensor(y, dtype=torch.float32)

class EnergyPredictorNet(nn.Module):
    def __init__(self):
        super().__init__()
        self.net = nn.Sequential(
            nn.Linear(7, 32),
            nn.ReLU(),
            nn.Linear(32, 16),
            nn.ReLU(),
            nn.Linear(16, 1)
        )
    def forward(self, x):
        return self.net(x)

model = EnergyPredictorNet()
loss_fn = nn.MSELoss()
optimizer = torch.optim.Adam(model.parameters(), lr=0.01)

loss_history = []
for epoch in range(400):
    optimizer.zero_grad()
    predictions = model(X_tensor)
    loss = loss_fn(predictions, y_tensor)
    loss.backward()
    optimizer.step()
    loss_history.append({"epoch": epoch + 1, "loss": round(loss.item(), 4)})

torch.save(model.state_dict(), "energy_model.pth")
pd.DataFrame(loss_history).to_csv("loss_history.csv", index=False)
print(f"DONE: Trained PyTorch NN! Final Loss: {loss_history[-1]['loss']}")

# Train Custom Local Trigram Language Model
with open("alert_corpus.txt", "r") as f:
    lines = f.read().splitlines()

transitions = defaultdict(list)
for line in lines:
    words = line.split()
    for i in range(len(words) - 2):
        key = f"{words[i]} {words[i+1]}"
        transitions[key].append(words[i + 2])

with open("campus_lm.json", "w") as f:
    json.dump(transitions, f)

print("DONE: Trained Local Language Model (campus_lm.json)!")
