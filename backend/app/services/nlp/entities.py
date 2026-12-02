import re
from typing import Any

# Biomedical entity extraction and normalization for literature analysis.
# Heuristic pattern and dictionary-based extraction; labeled as non-certified clinical NER.

DISEASE_PATTERNS = [
    r"\b(?:type\s+[12]\s+)?diabetes(?:\s+mellitus)?\b",
    r"\balzheimer(?:\'s)?(?:\s+disease)?\b",
    r"\bcardiovascular\s+disease\b",
    r"\bdiabetic\s+cardiomyopathy\b",
    r"\bcardiomyopathy\b",
    r"\bheart\s+failure\b",
    r"\bmyocardial\s+infarction\b",
    r"\bbreast\s+cancer\b",
    r"\blung\s+cancer\b",
    r"\bnon-small\s+cell\s+lung\s+cancer\b",
    r"\bglioblastoma(?:\s+multiforme)?\b",
    r"\bmelanoma\b",
    r"\blymphoma\b",
    r"\bleukemia\b",
    r"\bpneumonia\b",
    r"\btuberculosis\b",
    r"\bhypertension\b",
    r"\bstroke\b",
    r"\bchronic\s+kidney\s+disease\b",
    r"\bdiabetic\s+retinopathy\b",
    r"\bCOVID-19\b",
]

KNOWN_GENES = {
    "EGFR", "TP53", "BRCA1", "BRCA2", "KRAS", "HER2", "VEGFA", "VEGF",
    "APOE", "TNF", "IL6", "IL1B", "PDCD1", "CTLA4", "PD1", "PDL1",
    "AKT", "MTOR", "MAPT", "APP", "TAU", "AMYLOID", "PTEN", "MYC",
}

GENE_REGEX = re.compile(r"\b[A-Z]{2,8}[0-9]{0,2}\b")
EXCLUDED_GENE_TOKENS = {
    "DNA", "RNA", "PCR", "MRI", "CT", "PET", "USA", "WHO", "NIH", "FDA",
    "AUC", "ROC", "CXR", "FIG", "REF", "METHODS", "RESULTS",
}

DRUG_PATTERNS = [
    r"\bmetformin\b",
    r"\binsulin\b",
    r"\btemozolomide\b",
    r"\bpembrolizumab\b",
    r"\bnivolumab\b",
    r"\bdoxorubicin\b",
    r"\bpaclitaxel\b",
    r"\baspirin\b",
    r"\blisinopril\b",
    r"\blosartan\b",
    r"\batorvastatin\b",
    r"\bsimvastatin\b",
    r"\bempagliflozin\b",
    r"\bdapagliflozin\b",
]
DRUG_SUFFIX = re.compile(r"\b\w+(?:mab|nib|vir|cin|pril|sartan|statin|gliflozin)\b", re.I)

SYMPTOM_TERMS = [
    "fever", "cough", "fatigue", "dyspnea", "chest pain", "headache",
    "proteinuria", "hyperglycemia", "hypoglycemia", "edema", "shortness of breath",
    "cognitive decline", "memory loss", "weight loss",
]

PROCESS_TERMS = [
    "inflammation", "apoptosis", "metastasis", "angiogenesis",
    "insulin resistance", "oxidative stress", "immune evasion",
    "autophagy", "neurodegeneration", "fibrosis", "prognosis",
]

DIAGNOSTIC_TERMS = [
    "x-ray", "chest x-ray", "chest radiograph", "histopathology",
    "mri", "magnetic resonance imaging", "ct scan", "computed tomography",
    "pet scan", "biopsy", "elisa", "pcr", "flow cytometry", "immunohistochemistry",
]


def normalize_entity_name(name: str) -> str:
    """Normalize common biomedical synonyms and acronyms for knowledge graph consistency."""
    low = name.strip().lower()
    if "type 2 diabetes" in low or "t2d" in low or low == "diabetes mellitus":
        return "Type 2 Diabetes"
    if "type 1 diabetes" in low or "t1d" in low:
        return "Type 1 Diabetes"
    if "alzheimer" in low:
        return "Alzheimer's Disease"
    if "covid" in low:
        return "COVID-19"
    if low in {"x ray", "x-ray", "chest radiograph", "chest x-ray"}:
        return "Chest X-ray"
    if low in {"ct", "ct scan", "computed tomography"}:
        return "Computed Tomography"
    if low in {"mri", "magnetic resonance imaging"}:
        return "MRI"
    return name.strip().title() if len(name) > 3 else name.strip().upper()


def extract_entities(text: str) -> dict[str, list[str]]:
    """Extract categorized biomedical entities from paper text or abstract."""
    if not text:
        return {
            "diseases": [],
            "symptoms": [],
            "genes": [],
            "drugs": [],
            "processes": [],
            "diagnostics": [],
        }

    lower = text.lower()

    # 1. Diseases
    diseases: set[str] = set()
    for pat in DISEASE_PATTERNS:
        for m in re.finditer(pat, text, re.I):
            diseases.add(normalize_entity_name(m.group(0)))

    # 2. Symptoms
    symptoms: set[str] = set()
    for s in SYMPTOM_TERMS:
        if s in lower:
            symptoms.add(s.title())

    # 3. Genes / Proteins
    genes: set[str] = set()
    for token in text.split():
        clean_tok = re.sub(r"[^\w-]", "", token)
        upper_tok = clean_tok.upper()
        if upper_tok in KNOWN_GENES:
            genes.add(upper_tok)
        elif GENE_REGEX.match(clean_tok) and clean_tok not in EXCLUDED_GENE_TOKENS:
            if len(clean_tok) >= 3 and any(c.isupper() for c in clean_tok):
                genes.add(clean_tok)

    # 4. Drugs / Therapeutics
    drugs: set[str] = set()
    for pat in DRUG_PATTERNS:
        for m in re.finditer(pat, text, re.I):
            drugs.add(m.group(0).title())
    for m in DRUG_SUFFIX.finditer(text):
        token = m.group(0).title()
        if len(token) >= 4 and token.upper() not in EXCLUDED_GENE_TOKENS:
            drugs.add(token)

    # 5. Biological Processes
    processes: set[str] = set()
    for proc in PROCESS_TERMS:
        if proc in lower:
            processes.add(proc.title())

    # 6. Diagnostics
    diagnostics: set[str] = set()
    for diag in DIAGNOSTIC_TERMS:
        if diag in lower:
            diagnostics.add(normalize_entity_name(diag))

    return {
        "diseases": sorted(diseases)[:20],
        "symptoms": sorted(symptoms)[:20],
        "genes": sorted(genes)[:20],
        "drugs": sorted(drugs)[:20],
        "processes": sorted(processes)[:20],
        "diagnostics": sorted(diagnostics)[:20],
    }


def entities_flat(entities: dict[str, Any]) -> list[tuple[str, str]]:
    """Flatten categorized entity dictionary into list of (entity_type, name) tuples."""
    out: list[tuple[str, str]] = []
    for etype, values in entities.items():
        clean_type = etype.rstrip("s")
        for v in values or []:
            out.append((clean_type, str(v)))
    return out
