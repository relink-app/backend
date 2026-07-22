import string

import gensim
import nltk
import numpy as np
import pandas as pd
from sklearn.feature_extraction.text import TfidfVectorizer
from sklearn.metrics.pairwise import cosine_similarity
from unidecode import unidecode

from relink_backend.utils.link_recovery.heuristics import HeuristicChecker


class SimilarityCalculator:
    def __init__(self, pr_src, issue_src, model_path):
        nltk.download("stopwords")
        nltk.download("wordnet")
        self.issues = pd.read_csv(issue_src)
        self.issues.dropna(subset=["summary"], inplace=True)
        self.issues.reset_index(drop=True, inplace=True)
        self.issue_sums = [text for text in self.issues["summary"]]

        self.prs = pd.read_csv(pr_src)
        self.prs.dropna(subset=["Title"], inplace=True)
        self.prs.reset_index(drop=True, inplace=True)
        self.pr_titles = [text for text in self.prs["Title"]]

        self.corpus = SimilarityCalculator.pre_process(self.issue_sums + self.pr_titles)
        word_map = self.__embed(model_path)
        document_embeddings = self.__calculate_document_embedding(word_map)
        self.__calculate_sims(document_embeddings)
        self.__add_heuristics()

    def __embed(self, model_path):
        tfidf_vectorizer = TfidfVectorizer()
        self.frequencies = tfidf_vectorizer.fit_transform(self.corpus)
        word_map = np.zeros((len(tfidf_vectorizer.get_feature_names_out()), 300))
        model_w2v = gensim.models.KeyedVectors.load_word2vec_format(model_path, binary=True)

        for i, word in enumerate(tfidf_vectorizer.get_feature_names_out()):
            if word in model_w2v:
                word_map[i] = model_w2v[word]

        return word_map

    def __calculate_document_embedding(self, word_map):
        document_embeddings = np.zeros((len(self.corpus), 300))
        for i in range(len(self.corpus)):
            document_tfidf = self.frequencies[i].toarray().T
            nonzero_indices = np.nonzero(document_tfidf)[0]
            for j in nonzero_indices:
                document_embeddings[i] += word_map[j] * document_tfidf[j]

        return document_embeddings

    def __calculate_sims(self, document_embeddings):
        self.issue_embeddings = document_embeddings[: len(self.issue_sums)]
        self.pr_embeddings = document_embeddings[len(self.issue_sums) :]
        self.sims = cosine_similarity(self.pr_embeddings, self.issue_embeddings)

    def __add_heuristics(self, return_size=500):
        heuristic_checker = HeuristicChecker()
        for i in range(self.sims.shape[0]):
            pr = self.prs.iloc[i]
            top_issue_indices = np.flip(np.argsort(self.sims[i, :]))
            for j in top_issue_indices[:return_size]:
                issue = self.issues.iloc[j]
                score = heuristic_checker.overall_score(pr, issue)
                self.sims[i, j] += score

    @staticmethod
    def pre_process(corpus):
        stopset = nltk.corpus.stopwords.words("english") + list(string.punctuation)
        lemmatizer = nltk.stem.WordNetLemmatizer()

        for i in range(len(corpus)):
            corpus[i] = corpus[i].lower()
            corpus[i] = " ".join(
                [lemmatizer.lemmatize(w) for w in nltk.wordpunct_tokenize(corpus[i]) if w not in stopset]
            )
            corpus[i] = unidecode(corpus[i])

        return corpus

    def get_most_similar(self, pr_id, return_size=3):
        pr_index = self.prs.index[self.prs["ID"] == pr_id].tolist()[0]
        top_issue_indices = np.flip(np.argsort(self.sims[pr_index, :]))
        issue_ids = self.issues.iloc[top_issue_indices]["ID"].tolist()
        top_sims = self.sims[pr_index, top_issue_indices].tolist()

        return list(zip(issue_ids, top_sims))[:return_size]

    def get_similarity(self, pr_id, issue_id):
        pr_index = self.prs.index[self.prs["Pull Request ID"] == pr_id].tolist()[0]
        issue_index = self.issues.index[self.issues["Issue ID"] == issue_id].tolist()[0]
        return self.sims[pr_index, issue_index]

    def generate_top_sims_csv(self, path):
        res = []
        for pr_id in self.prs["ID"]:
            row = [pr_id]
            for item in self.get_most_similar(pr_id=pr_id, return_size=5):
                row.extend(list(item))
            res.append(row)

        header = (
            "Pull Request ID,Issue ID 1,Score 1,Issue ID 2,Score 2,Issue ID 3,Score 3,Issue ID 4,Score 4,Issue ID"
            " 5,Score 5"
        )
        np.savetxt(
            path,
            np.array(res),
            fmt=["%d", "%d", "%.2f", "%d", "%.2f", "%d", "%.2f", "%d", "%.2f", "%d", "%.2f"],
            delimiter=",",
            header=header,
        )
