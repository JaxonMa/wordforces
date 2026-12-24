import json
import bisect


def load_words() -> tuple:
    cet4, cet6, ielts, toefl = [[] for _ in range(4)]
    with open(r"./raw/cet4.jsonl", "r") as f:
        while line := json.loads(f.readline()):
            line["book"] = "cet4"
            cet4.append(line)
    with open(r"./raw/cet6.jsonl", "r") as f:
        while line := json.loads(f.readline()):
            line["book"] = "cet6"
            cet6.append(line)
    with open(r"./raw/ielts.jsonl", "r") as f:
        while line := json.loads(f.readline()):
            line["book"] = "ielts"
            ielts.append(line)
    with open(r"./raw/toefl.jsonl", "r") as f:
        while line := json.loads(f.readline()):
            line["book"] = "toefl"
            toefl.append(line)
    return cet4, cet6, ielts, toefl


def load_freq() -> dict:
    wordlist = json.load(open(r"./raw/wordfreq.json"))
    return dict(wordlist)


def consolidate(wordlist: tuple, freq: dict) -> list:
    # cet4, cet6, ielts, toefl = wordlist
    consolidated_data = []
    for i in range(len(wordlist)):
        for word in wordlist[i]:
            books = []
            if i + 1 < len(wordlist):
                for book in wordlist[i + 1]:
                    idx = bisect.bisect_left(book, word, key=lambda w: w["word"])
                    if idx < len(book) and book[idx]["word"] == word["word"]:
                        books.append(book[idx]["book"])
            word["books"] = books
            consolidated_data.append(word)
    return consolidated_data

def main() -> None:
    pass

if __name__ == "__main__":
    main()
