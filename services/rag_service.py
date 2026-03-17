import chromadb
from sentence_transformers import SentenceTransformer
from typing import List

_model = SentenceTransformer("all-MiniLM-L6-v2")
_client = chromadb.PersistentClient(path="./chroma_store")


def _get_collection(name: str):
    return _client.get_or_create_collection(
        name=name, metadata={"hnsw:space": "cosine"}
    )


def add_report_to_memory(report_id: int, text: str):
    col = _get_collection("patient_reports")
    chunks = [text[i : i + 500] for i in range(0, len(text), 500)]
    if not chunks:
        chunks = [text]
    embeddings = _model.encode(chunks).tolist()
    col.add(
        documents=chunks,
        embeddings=embeddings,
        ids=[f"r{report_id}_chunk{i}" for i in range(len(chunks))],
        metadatas=[{"report_id": str(report_id)} for _ in chunks],
    )


def get_relevant_context(query: str, n_results: int = 4) -> str:
    results = []
    for col_name in ["medical_knowledge", "patient_reports"]:
        col = _get_collection(col_name)
        if col.count() == 0:
            continue
        q_embed = _model.encode([query]).tolist()
        try:
            res = col.query(
                query_embeddings=q_embed, n_results=min(n_results, col.count())
            )
            if res and res.get("documents"):
                results.extend(res["documents"][0])
        except Exception:
            continue
    return "\n---\n".join(results)


def seed_medical_knowledge():
    col = _get_collection("medical_knowledge")
    if col.count() > 0:
        return

    knowledge = [
        "Hemoglobin normal range India: Men 13-17 g/dL, Women 12-15 g/dL. Low = anemia.",
        "Fasting Blood Glucose normal: 70-100 mg/dL. Pre-diabetic: 100-125. Diabetic: >126.",
        "HbA1c normal: below 5.7%. Pre-diabetic: 5.7-6.4%. Diabetic: 6.5% and above.",
        "TSH normal range: 0.4-4.0 mIU/L. High TSH indicates hypothyroidism.",
        "Vitamin D normal India: 30-100 ng/mL. Deficiency common in Indian population.",
        "Vitamin B12 normal: 200-900 pg/mL. Vegetarians in India often deficient.",
        "LDL Cholesterol: below 100 mg/dL optimal. Above 160 high risk.",
        "Creatinine normal: Men 0.7-1.3 mg/dL, Women 0.6-1.1 mg/dL. High = kidney stress.",
        "Platelets normal: 1.5-4.0 lakh/cumm. Low platelets may indicate dengue or ITP.",
        "ALT (SGPT) normal: 7-56 U/L. Elevated indicates liver stress.",
        "AST (SGOT) normal: 10-40 U/L. Elevated indicates liver damage.",
        "Total Bilirubin normal: 0.1-1.2 mg/dL. High indicates liver/gallbladder issues.",
        "Total Cholesterol normal: below 200 mg/dL. Above 240 high risk.",
        "HDL Cholesterol normal: above 60 mg/dL. Low HDL increases heart disease risk.",
        "Triglycerides normal: below 150 mg/dL. Above 200 high risk.",
        "WBC (White Blood Cell) normal: 4,000-11,000/cumm. Low indicates infection risk.",
        "RBC (Red Blood Cell) normal: Men 4.5-5.5 million/cumm, Women 4.0-5.0 million/cumm.",
        "T3 (Triiodothyronine) normal: 0.8-2.0 ng/mL. Low indicates hypothyroidism.",
        "T4 (Thyroxine) normal: 5.0-12.0 μg/dL. Low indicates hypothyroidism.",
        "Uric Acid normal: Men 3.4-7.0 mg/dL, Women 2.4-6.0 mg/dL. High = gout risk.",
    ]
    embeddings = _model.encode(knowledge).tolist()
    col.add(
        documents=knowledge,
        embeddings=embeddings,
        ids=[f"med_{i}" for i in range(len(knowledge))],
    )
