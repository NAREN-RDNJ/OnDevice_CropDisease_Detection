ADVICE = {
    "bacterial_spot": ("Bacterial spot", "bacterial", {
        "Mild": "Remove the few affected leaves and keep foliage dry (water at the base, not overhead). Check the plants again in 3-4 days.",
        "Moderate": "Remove and bag infected leaves, avoid working among wet plants, and ask your local agriculture office whether a copper-based spray is suitable for your area.",
        "Severe": "Spread is likely. Remove badly affected plants, do not compost them, disinfect tools, and follow your agriculture office's advice on sprays. Plan crop rotation and use clean seed next season.",
    }),
    "early_blight": ("Early blight", "fungal", {
        "Mild": "Remove the affected lower leaves, mulch the soil to stop spore splash, and water at the base. Monitor every 3-4 days.",
        "Moderate": "Remove infected leaves, improve spacing and air flow, and avoid wetting the foliage. Ask your agriculture office about a suitable protective fungicide.",
        "Severe": "Remove heavily infected leaves and plants, start a fungicide programme as advised locally, and clear plant debris after harvest. Rotate crops next season.",
    }),
    "late_blight": ("Late blight", "fungal", {
        "Mild": "Late blight spreads fast in cool, wet weather. Remove affected leaves now, keep foliage dry, and check neighbouring plants daily.",
        "Moderate": "Act quickly: remove and bag infected plants or leaves (do not compost) and contact your agriculture office about an approved fungicide for your area.",
        "Severe": "Very contagious. Remove and destroy infected plants promptly to protect the rest of the crop, and get local advice on protective spraying right away.",
    }),
    "leaf_mold": ("Leaf mold", "fungal", {
        "Mild": "Reduce humidity: improve ventilation, space plants, and avoid wetting leaves. Remove the affected leaves.",
        "Moderate": "Remove infected leaves, open up the canopy for air flow, and keep leaves dry. Ask your agriculture office about a suitable fungicide.",
        "Severe": "Remove badly affected plants, lower humidity as much as possible, and follow local fungicide advice. Choose resistant varieties next season.",
    }),
    "septoria_leaf_spot": ("Septoria leaf spot", "fungal", {
        "Mild": "Remove the spotted lower leaves, mulch the soil, and water at the base.",
        "Moderate": "Remove infected leaves, avoid overhead watering, and ask your agriculture office about a protective fungicide.",
        "Severe": "Remove heavily affected plants, follow local fungicide advice, clear all debris after harvest, and rotate crops for a few seasons.",
    }),
    "spider_mites": ("Spider mites", "pest", {
        "Mild": "Check the underside of leaves for tiny mites and webbing. A strong spray of water can reduce them. Avoid dust and water stress.",
        "Moderate": "Remove the worst leaves and treat the plants as advised by your agriculture office (soap or oil sprays are common first steps). Try to protect natural predators.",
        "Severe": "Infestations spread quickly in hot, dry weather. Remove badly affected plants and get local advice on a suitable miticide. Keep plants well watered.",
    }),
    "target_spot": ("Target spot", "fungal", {
        "Mild": "Remove the affected leaves, improve air flow, and water at the base.",
        "Moderate": "Remove infected leaves, thin the canopy, and ask your agriculture office about a protective fungicide.",
        "Severe": "Remove heavily affected plants, follow local fungicide advice, clean up debris after harvest, and rotate crops.",
    }),
    "yellow_leaf_curl_virus": ("Yellow leaf curl virus", "viral", {
        "Mild": "There is no cure. The virus is spread by whiteflies: control them (yellow sticky traps, fine nets, weed removal) and watch nearby plants.",
        "Moderate": "There is no cure. Remove and destroy infected plants early so whiteflies cannot carry the virus onward, and control whiteflies.",
        "Severe": "There is no cure. Remove and destroy infected plants, control whiteflies, and use tolerant varieties and virus-free seedlings next time.",
    }),
    "mosaic_virus": ("Mosaic virus", "viral", {
        "Mild": "There is no cure. The virus spreads on hands and tools: wash hands, disinfect tools, and avoid handling healthy plants after infected ones.",
        "Moderate": "There is no cure. Remove infected plants, disinfect tools and hands, and keep weeds down around the crop.",
        "Severe": "There is no cure. Remove and destroy infected plants, disinfect everything that touched them, and use certified virus-free seed next season.",
    }),
    "healthy": ("Healthy", "healthy", {
        "None": "No disease detected. Keep monitoring the plants, water at the base and keep good spacing.",
    }),
}

GENERAL_FOOTER = ("General guidance only. Please confirm treatment with your local agriculture "
                  "extension office before spraying.")

_KEYWORDS = [
    ("healthy", "healthy"),
    ("bacterial", "bacterial_spot"),
    ("early", "early_blight"),
    ("late", "late_blight"),
    ("mold", "leaf_mold"),
    ("mould", "leaf_mold"),
    ("septoria", "septoria_leaf_spot"),
    ("spider", "spider_mites"),
    ("mite", "spider_mites"),
    ("target", "target_spot"),
    ("curl", "yellow_leaf_curl_virus"),
    ("yellow", "yellow_leaf_curl_virus"),
    ("mosaic", "mosaic_virus"),
]


def canonical_name(label):
    text = "".join(c.lower() if c.isalnum() else " " for c in str(label))
    for word, key in _KEYWORDS:
        if word in text.split() or word in text:
            return key
    return None


def display_name(label):
    key = canonical_name(label)
    return ADVICE[key][0] if key else str(label)


def kind_of(label):
    key = canonical_name(label)
    return ADVICE[key][1] if key else "unknown"


def get_advice(label, level):
    key = canonical_name(label)
    if key is None:
        return "No advice is stored for this class. Please ask your local agriculture office."
    levels = ADVICE[key][2]
    if level in levels:
        return levels[level]
    if key == "healthy":
        return levels["None"]
    return levels.get("Moderate", next(iter(levels.values())))


ALL_CLASSES = [(k, v[0]) for k, v in ADVICE.items()]

if __name__ == "__main__":
    tests = ["Tomato___Early_blight", "Tomato_Early_blight", "Tomato___healthy", "Tomato___Late_blight",
             "Tomato___Leaf_Mold", "Tomato___Septoria_leaf_spot",
             "Tomato___Spider_mites Two-spotted_spider_mite", "Tomato___Target_Spot",
             "Tomato___Tomato_Yellow_Leaf_Curl_Virus", "Tomato___Tomato_mosaic_virus",
             "Tomato___Bacterial_spot", "something else"]
    for t in tests:
        print("%-48s -> %s" % (t, canonical_name(t)))
