# run_pipeline.py
import csv
from objects import Corpus
from collect_data import build_corpus
from phrase_mining import collect_global_counts, compute_pmi_for_bigrams
from tfidf_scoring import compute_faculty_tfidf


def read_faculty_csv(path: str):
    faculty_input = []
    with open(path, newline="", encoding="utf-8-sig") as f:
        reader = csv.DictReader(f)
        for row in reader:
            faculty_input.append(
                {
                    "name": row["name"].strip(),
                    "orcid_id": row["orcid_id"].strip(),
                }
            )
    return faculty_input


def main():
    faculty_input = read_faculty_csv("faculty.csv")

    # 1) collect data (ORCID + OpenAlex)
    corpus: Corpus = build_corpus(faculty_input)

    # 2) global phrase mining
    collect_global_counts(corpus)
    good_phrases = compute_pmi_for_bigrams(corpus, min_freq=3, min_pmi=2.0)

    # 3) faculty-level TF-IDF scoring over those phrases
    compute_faculty_tfidf(corpus, good_phrases, top_k=15)

    # 4) export CSV of keywords
    import csv
    with open("faculty_keywords_v2.csv", "w", newline="", encoding="utf-8") as f:
        writer = csv.writer(f)
        writer.writerow(["name", "orcid_id", "core_phrases"])
        for fac in corpus.faculty_list:
            writer.writerow([
                fac.name,
                fac.orcid_id,
                " | ".join(fac.core_phrases),
            ])


if __name__ == "__main__":
    main()
