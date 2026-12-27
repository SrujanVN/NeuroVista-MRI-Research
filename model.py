import numpy as np
import torch
from torch import nn
from torch.nn import functional as F
from torchvision import models, transforms
from PIL import Image

CLASSES = ("PD", "normal", "unknown")
MODEL_NAMES = ("densenet121", "efficientnet_b3")


class MRIClassifier(nn.Module):
    def __init__(self, model_name):
        super().__init__()
        if model_name not in MODEL_NAMES:
            raise ValueError("Unsupported model")
        self.model_name = model_name
        self.backbone = getattr(models, model_name)(weights=None)
        old = self.backbone.classifier
        features = old.in_features if isinstance(old, nn.Linear) else old[1].in_features
        self.backbone.classifier = nn.Sequential(
            nn.Dropout(0.5), nn.Linear(features, 512), nn.ReLU(inplace=True),
            nn.BatchNorm1d(512), nn.Dropout(0.25), nn.Linear(512, 256),
            nn.ReLU(inplace=True), nn.BatchNorm1d(256), nn.Dropout(0.15),
            nn.Linear(256, 3),
        )

    def feature_maps(self, x):
        maps = self.backbone.features(x)
        return F.relu(maps) if self.model_name.startswith("densenet") else maps

    def classify(self, maps):
        return self.backbone.classifier(torch.flatten(F.adaptive_avg_pool2d(maps, 1), 1))

    def forward(self, x):
        return self.classify(self.feature_maps(x))


preprocess = transforms.Compose([
    transforms.Resize((224, 224)), transforms.ToTensor(),
    transforms.Normalize([0.485, 0.456, 0.406], [0.229, 0.224, 0.225]),
])


def predict(model, image, device):
    image = image.convert("L").convert("RGB").resize((224, 224), Image.Resampling.BILINEAR)
    x = preprocess(image).unsqueeze(0).to(device)
    with torch.enable_grad():
        maps = model.feature_maps(x.requires_grad_(True))
        logits = model.classify(maps)
        probabilities = logits.softmax(dim=1)[0].detach().cpu().tolist()
        index = int(logits.argmax(dim=1).item())
        gradients = torch.autograd.grad(logits[0, index], maps)[0]
        cam = F.relu((gradients.mean((2, 3), keepdim=True) * maps).sum(1, keepdim=True))
        cam = F.interpolate(cam, size=(224, 224), mode="bilinear", align_corners=False)[0, 0]
        cam = (cam / cam.max().clamp(min=1e-8)).detach().cpu().numpy()
    # Continuous blue-to-red color map, blended with the grayscale input.
    color = np.stack([np.clip(2 * cam, 0, 1),
                      np.clip(2 - abs(4 * cam - 2), 0, 1),
                      np.clip(2 - 2 * cam, 0, 1)], axis=-1)
    base = np.asarray(image).astype(float) / 255
    overlay = Image.fromarray(np.uint8(np.clip(0.6 * base + 0.4 * color, 0, 1) * 255))
    return CLASSES[index], dict(zip(CLASSES, probabilities)), image, overlay
