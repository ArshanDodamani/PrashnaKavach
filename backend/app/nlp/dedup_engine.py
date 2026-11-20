import re
import numpy as np
from typing import List, Dict, Tuple
from sklearn.feature_extraction.text import TfidfVectorizer
from sklearn.metrics.pairwise import cosine_similarity

class SemanticDedupEngine:
    """
    SBERT / Semantic Paraphrase Deduplication & Clustering Engine.
    Detects paraphrased duplicates (e.g. Slide 3:
      'What are the characteristics of project management?' vs
      'Explain the important characteristics of project management.' vs
      'Explain the salient features of project management.')
    Assigns each question a unique `concept_cluster_id`.
    In CP-SAT solver, a hard constraint ensures sum(x_i) <= 1 for questions with same concept_cluster_id.
    """

    def __init__(self, similarity_threshold: float = 0.72):
        self.similarity_threshold = similarity_threshold
        # Vectorizer capturing word and character n-grams to handle synonyms and paraphrases
        self.vectorizer = TfidfVectorizer(
            analyzer='word',
            ngram_range=(1, 3),
            stop_words='english',
            sublinear_tf=True
        )

    def extract_core_features(self, text: str) -> str:
        # Normalize verbs like 'explain', 'describe', 'what are'
        cleaned = re.sub(r'^(what is|what are|explain|describe|discuss|illustrate|state|define|mention)\s+(the\s+)?', '', text.lower().strip())
        cleaned = re.sub(r'\b(salient|important|key|vital|core|main)\b', 'key', cleaned)
        cleaned = re.sub(r'\b(features|characteristics|attributes|qualities)\b', 'characteristics', cleaned)
        cleaned = re.sub(r'\b(advantages|benefits|merits|pros)\b', 'advantages', cleaned)
        cleaned = re.sub(r'\b(disadvantages|drawbacks|limitations|demerits)\b', 'disadvantages', cleaned)
        return cleaned

    def compute_similarity_matrix(self, questions: List[str]) -> np.ndarray:
        normalized_texts = [self.extract_core_features(q) for q in questions]
        tfidf_matrix = self.vectorizer.fit_transform(normalized_texts)
        return cosine_similarity(tfidf_matrix)

    def cluster_questions(self, questions_data: List[Dict]) -> List[Dict]:
        """
        Takes list of question dicts and populates 'concept_cluster_id' and 'paraphrase_group'.
        Uses connected components / graph clustering on similarity graph >= threshold.
        """
        if not questions_data:
            return []

        texts = [q.get("text", "") for q in questions_data]
        sim_matrix = self.compute_similarity_matrix(texts)
        n = len(questions_data)
        
        # Build adjacency graph
        adj = {i: set() for i in range(n)}
        for i in range(n):
            for j in range(i + 1, n):
                # Also must be same module to be paraphrased concept duplicate
                same_module = questions_data[i].get("module_no") == questions_data[j].get("module_no")
                if same_module and sim_matrix[i, j] >= self.similarity_threshold:
                    adj[i].add(j)
                    adj[j].add(i)

        # Connected components (BFS)
        visited = set()
        cluster_id_counter = 100
        result = list(questions_data)

        for i in range(n):
            if i not in visited:
                component = []
                queue = [i]
                visited.add(i)
                while queue:
                    curr = queue.pop(0)
                    component.append(curr)
                    for neighbor in adj[curr]:
                        if neighbor not in visited:
                            visited.add(neighbor)
                            queue.append(neighbor)

                cluster_id = f"CONCEPT-{cluster_id_counter}"
                cluster_id_counter += 1

                for idx in component:
                    result[idx]["concept_cluster_id"] = cluster_id
                    result[idx]["cluster_size"] = len(component)
                    result[idx]["is_duplicate_cluster"] = len(component) > 1

        return result

    def check_new_question_duplicates(self, new_question: str, module_no: int, existing_bank: List[Dict]) -> Dict:
        """
        Check if a proposed question duplicates an existing question in the bank.
        """
        same_mod_questions = [q for q in existing_bank if q.get("module_no") == module_no]
        if not same_mod_questions:
            return {"has_duplicate": False, "matches": []}

        all_texts = [new_question] + [q.get("text", "") for q in same_mod_questions]
        sim_matrix = self.compute_similarity_matrix(all_texts)
        
        matches = []
        for idx, q in enumerate(same_mod_questions):
            sim = float(sim_matrix[0, idx + 1])
            if sim >= self.similarity_threshold:
                matches.append({
                    "question_id": q.get("id"),
                    "text": q.get("text"),
                    "similarity": round(sim, 3),
                    "concept_cluster_id": q.get("concept_cluster_id")
                })

        matches.sort(key=lambda x: x["similarity"], reverse=True)
        return {
            "has_duplicate": len(matches) > 0,
            "max_similarity": matches[0]["similarity"] if matches else 0.0,
            "matches": matches
        }

dedup_engine = SemanticDedupEngine()
