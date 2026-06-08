"""
analyzer.py — AI/NLP engine for CivicAI
========================================
Implements:
  1. Issue classification (category detection via keyword NLP)
  2. Multi-factor priority scoring (0–100)
  3. Sentiment analysis (positive/negative/neutral)
  4. Estimated resolution time per category + priority

No heavy ML dependencies — uses keyword-based NLP that runs anywhere.
Easily swap classify() with a transformers model for production.
"""

import re
from collections import defaultdict


# ── Category keyword maps ─────────────────────────────────────────────────────
CATEGORY_KEYWORDS = {
    "Roads & Potholes": [
        "pothole", "road", "crater", "bump", "tar", "asphalt", "pavement",
        "highway", "broken road", "divider", "footpath", "sidewalk", "tile",
        "manhole", "cover missing", "speed breaker", "bridge", "flyover",
    ],
    "Water & Sewage": [
        "water", "pipe", "leak", "sewage", "drain", "drainage", "overflow",
        "flood", "stagnant", "waterlogging", "supply", "tap", "borewell",
        "shortage", "tanker", "contamination", "dirty water", "sewer",
    ],
    "Electricity": [
        "power", "electricity", "light", "street light", "transformer",
        "wire", "electric", "outage", "cut", "blackout", "pole", "voltage",
        "short circuit", "cable", "substation",
    ],
    "Garbage & Sanitation": [
        "garbage", "waste", "trash", "litter", "dump", "smell", "dirty",
        "hygiene", "sanitation", "compost", "bin", "collection", "sweeping",
        "cleanliness", "open defecation", "sewage smell",
    ],
    "Environment & Parks": [
        "tree", "park", "garden", "lake", "pond", "pollution", "noise",
        "smoke", "dust", "encroachment", "green", "plant", "forest",
        "illegal dumping", "construction debris", "mosquito", "breeding",
    ],
    "Public Safety": [
        "accident", "danger", "unsafe", "theft", "crime", "fire", "dog",
        "stray", "attack", "signal", "traffic", "illegal", "menace",
        "harassment", "violence", "shooting", "robbery", "cctv",
    ],
    "Construction & Infrastructure": [
        "construction", "building", "demolition", "wall", "digging",
        "excavation", "unauthorized", "permit", "structure", "collapse",
        "foundation", "slab", "cement",
    ],
    "Public Transport": [
        "bus", "auto", "metro", "railway", "stop", "shelter", "route",
        "timing", "driver", "conductor", "overcrowding", "fare",
    ],
    "Health & Hospitals": [
        "hospital", "clinic", "doctor", "medicine", "health", "ambulance",
        "disease", "dengue", "malaria", "covid", "vaccination", "dead animal",
    ],
    "Other": [],
}

# ── Urgency keywords that boost score ─────────────────────────────────────────
URGENCY_KEYWORDS = {
    "critical": ["accident", "danger", "injured", "death", "fire", "collapse",
                 "burst", "attack", "emergency", "flooded", "explosion"],
    "high":     ["weeks", "month", "severe", "many days", "every day",
                 "school", "hospital", "children", "elderly", "blocked"],
    "medium":   ["broken", "missing", "not working", "overflow", "smell",
                 "unsafe", "regular", "daily"],
}

# ── Base resolution times (days) per category ─────────────────────────────────
BASE_RESOLUTION = {
    "Roads & Potholes":           7,
    "Water & Sewage":             3,
    "Electricity":                2,
    "Garbage & Sanitation":       1,
    "Environment & Parks":       14,
    "Public Safety":              1,
    "Construction & Infrastructure": 21,
    "Public Transport":           5,
    "Health & Hospitals":         1,
    "Other":                     10,
}

# ── Ward vulnerability map (higher = more issues historically) ────────────────
WARD_VULNERABILITY = defaultdict(lambda: 1.0, {
    "Ward 1": 1.2, "Ward 2": 1.0, "Ward 3": 1.3,
    "Ward 4": 1.1, "Ward 5": 1.4, "Ward 6": 1.5,
    "Ward 7": 0.9, "Ward 8": 1.0, "Ward 9": 1.2,
})


class IssueAnalyzer:

    # ── 1. CLASSIFY ───────────────────────────────────────────────────────────
    def classify(self, text: str) -> str:
        """
        Keyword-frequency classification.
        Counts how many keywords from each category appear in the text.
        Returns the category with the highest match count.
        """
        text_lower = text.lower()
        scores = {}
        for category, keywords in CATEGORY_KEYWORDS.items():
            if category == "Other":
                continue
            score = sum(1 for kw in keywords if kw in text_lower)
            scores[category] = score

        best = max(scores, key=scores.get)
        return best if scores[best] > 0 else "Other"

    # ── 2. PRIORITY SCORE ─────────────────────────────────────────────────────
    def priority_score(self, title: str, description: str, category: str, ward: str) -> int:
        """
        Multi-factor priority scorer (0–100):
          • Base category weight          (0–25)
          • Urgency keyword signals        (0–35)
          • Text length (detail = concern) (0–10)
          • Ward vulnerability factor      (multiplier)
          • Random variance for realism   (±5)
        """
        text = (title + " " + description).lower()
        score = 0

        # Factor 1: Category base weight
        category_weights = {
            "Public Safety": 25,
            "Water & Sewage": 22,
            "Electricity": 20,
            "Health & Hospitals": 24,
            "Roads & Potholes": 18,
            "Garbage & Sanitation": 15,
            "Environment & Parks": 12,
            "Public Transport": 14,
            "Construction & Infrastructure": 16,
            "Other": 10,
        }
        score += category_weights.get(category, 10)

        # Factor 2: Urgency keyword detection
        for kw in URGENCY_KEYWORDS["critical"]:
            if kw in text:
                score += 12
                break
        for kw in URGENCY_KEYWORDS["high"]:
            if kw in text:
                score += 8
                break
        for kw in URGENCY_KEYWORDS["medium"]:
            if kw in text:
                score += 4
                break

        # Factor 3: Description length (detail signals concern)
        word_count = len(description.split())
        if word_count > 30:   score += 10
        elif word_count > 15: score += 6
        elif word_count > 5:  score += 3

        # Factor 4: Ward vulnerability
        wv = WARD_VULNERABILITY[ward]
        score = int(score * wv)

        # Small variance (simulates real-world noise)
        import random
        score += random.randint(-3, 5)

        return max(10, min(100, score))

    # ── 3. PRIORITY LABEL ─────────────────────────────────────────────────────
    def priority_label(self, score: int) -> str:
        if score >= 75: return "Critical"
        if score >= 55: return "High"
        if score >= 35: return "Medium"
        return "Low"

    # ── 4. ESTIMATED RESOLUTION ───────────────────────────────────────────────
    def estimated_resolution(self, category: str, priority_score: int) -> int:
        """
        Base days × priority factor.
        Higher priority → faster resolution expected.
        """
        base = BASE_RESOLUTION.get(category, 10)
        if priority_score >= 75:   factor = 0.5   # urgent: resolve in half time
        elif priority_score >= 55: factor = 0.75
        elif priority_score >= 35: factor = 1.0
        else:                      factor = 1.5    # low priority: slower
        return max(1, int(base * factor))

    # ── 5. SENTIMENT ANALYSIS ─────────────────────────────────────────────────
    def sentiment(self, text: str) -> str:
        """
        Lexicon-based sentiment (no ML needed).
        Returns: Frustrated / Concerned / Neutral / Positive
        """
        text_lower = text.lower()
        frustrated_words = ["terrible", "worst", "unbearable", "disgusting",
                            "pathetic", "useless", "no action", "ignored",
                            "nothing done", "shame", "outrageous"]
        concerned_words  = ["dangerous", "unsafe", "worried", "health",
                             "children", "risk", "accident", "urgent", "help"]
        positive_words   = ["thank", "good", "better", "improved", "fixed",
                             "appreciate", "resolved"]

        if any(w in text_lower for w in frustrated_words): return "Frustrated"
        if any(w in text_lower for w in concerned_words):  return "Concerned"
        if any(w in text_lower for w in positive_words):   return "Positive"
        return "Neutral"
