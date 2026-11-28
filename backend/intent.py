
import re
import math
from collections import Counter, defaultdict


class TFIDFNaiveBayes:
    def __init__(self):
        self.vocabulary = set()
        self.idf = {}
        self.class_counts = Counter()
        self.feature_counts = defaultdict(Counter)
        self.class_totals = Counter()
        self.total_docs = 0
        self.classes = []

    def tokenize(self, text):
        words = re.findall(r"[a-zA-Z0-9_]+", text.lower())

        # Unigrams + bigrams
        tokens = words[:]
        tokens += [
            words[i] + "_" + words[i + 1]
            for i in range(len(words) - 1)
        ]
        return tokens

    def fit(self, samples):
        self.total_docs = len(samples)
        self.classes = sorted(set(label for _, label in samples))

        document_frequency = Counter()

        for text, label in samples:
            tokens = self.tokenize(text)
            document_frequency.update(set(tokens))
            self.class_counts[label] += 1

        self.vocabulary = set(document_frequency)

        for word, frequency in document_frequency.items():
            self.idf[word] = math.log(
                (1 + self.total_docs) / (1 + frequency)
            ) + 1

        for text, label in samples:
            tokens = self.tokenize(text)
            counts = Counter(tokens)
            total = sum(counts.values()) or 1

            for word, count in counts.items():
                if word in self.vocabulary:
                    tf = count / total
                    tfidf = tf * self.idf[word]
                    self.feature_counts[label][word] += tfidf
                    self.class_totals[label] += tfidf

    def predict(self, text):
        tokens = Counter(self.tokenize(text))
        total = sum(tokens.values()) or 1

        scores = {}

        for label in self.classes:
            prior = math.log(
                self.class_counts[label] / self.total_docs
            )

            vocabulary_size = len(self.vocabulary) or 1
            denominator = (
                self.class_totals[label] + vocabulary_size
            )

            score = prior

            for word, count in tokens.items():
                if word not in self.vocabulary:
                    continue

                tfidf = (count / total) * self.idf[word]

                probability = (
                    self.feature_counts[label][word] + 1
                ) / denominator

                score += tfidf * math.log(probability)

            scores[label] = score

        return max(scores, key=scores.get)


training_data = [
    # DEBUG
    ("debug this code", "DEBUG"),
    ("fix this error", "DEBUG"),
    ("why is my program crashing", "DEBUG"),
    ("I am getting an exception", "DEBUG"),
    ("find the bug in my python code", "DEBUG"),
    ("my application is not working", "DEBUG"),
    ("resolve this traceback", "DEBUG"),
    ("correct the syntax error", "DEBUG"),
    ("help me troubleshoot this issue", "DEBUG"),
    ("my code gives unexpected output", "DEBUG"),
    ("fix this java program", "DEBUG"),
    ("why does this function fail", "DEBUG"),

    # GENERATE
    ("generate python code", "GENERATE"),
    ("write a program to sort an array", "GENERATE"),
    ("create a login page using html css", "GENERATE"),
    ("build a REST API using fastapi", "GENERATE"),
    ("implement binary search in java", "GENERATE"),
    ("write a function for factorial", "GENERATE"),
    ("generate a SQL query", "GENERATE"),
    ("create a calculator application", "GENERATE"),
    ("make a program to reverse a string", "GENERATE"),
    ("develop a chatbot using python", "GENERATE"),
    ("give me code for linked list", "GENERATE"),
    ("implement this feature", "GENERATE"),

    # EXPLAIN
    ("explain python loops", "EXPLAIN"),
    ("what is machine learning", "EXPLAIN"),
    ("how does recursion work", "EXPLAIN"),
    ("explain this code line by line", "EXPLAIN"),
    ("teach me object oriented programming", "EXPLAIN"),
    ("what does this function do", "EXPLAIN"),
    ("describe the working of an API", "EXPLAIN"),
    ("why do we use decorators", "EXPLAIN"),
    ("explain the difference between list and tuple", "EXPLAIN"),
    ("help me understand neural networks", "EXPLAIN"),
    ("what is the purpose of a database index", "EXPLAIN"),
    ("explain this algorithm", "EXPLAIN"),

    # CHAT
    ("hello", "CHAT"),
    ("hi there", "CHAT"),
    ("hey how are you", "CHAT"),
    ("good morning", "CHAT"),
    ("thank you so much", "CHAT"),
    ("what are you doing", "CHAT"),
    ("who are you", "CHAT"),
    ("nice to meet you", "CHAT"),
    ("let us start", "CHAT"),
    ("that is awesome", "CHAT"),
    ("good job", "CHAT"),
    ("see you later", "CHAT"),
]

model = TFIDFNaiveBayes()
model.fit(training_data)


def classify_intent(message: str) -> str:
    if not message or not message.strip():
        return "CHAT"

    return model.predict(message)
