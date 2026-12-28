from pathlib import Path
import frontmatter
from fastembed import TextEmbedding
from langchain_text_splitters import RecursiveCharacterTextSplitter
from qdrant_client import models, QdrantClient
from tqdm import tqdm

COLLECTION_NAME = "memory"
CHUNK_SIZE=500
CHUNK_OVERLAP=100
CORPUS_PATH = Path(__file__).parent.parent / "data"

EMBEDDING_MODEL = "BAAI/bge-small-en-v1.5" # qdrant (fastembed) default local model
VECTOR_SIZE = 384 # vector size of this model


def load_client():
    return QdrantClient(path="qdrant_data")

def ingest():
    splitter = RecursiveCharacterTextSplitter(chunk_size=CHUNK_SIZE,chunk_overlap=CHUNK_OVERLAP)
    all_chunks = []

    for file in sorted(CORPUS_PATH.rglob("*.md")):
        # index.md files only list links to other articles
        if file.name == "index.md":
            continue

        print("----- loading file - ", file.name)

        # article.metadata = top section, article.content = text without the top section
        article = frontmatter.load(file)
        file_path = file.relative_to(CORPUS_PATH)

        file_chunks = splitter.split_text(article.content)
        print("file_chunks count = ", len(file_chunks))

        for chunk_index, chunk in enumerate(file_chunks):
            all_chunks.append({
                "document": f"Source: {file.name}\n\n{chunk}",
                "metadata": {
                    **article.metadata,
                    "source": file.name,
                    "product": file_path.parts[0],
                    "file_path": file_path.as_posix(),
                    "chunk_index": chunk_index,
                }
            })

    print("all_chunks count = ", len(all_chunks))

    texts = []
    for chunk in all_chunks:
        texts.append(chunk["document"])

    client = load_client()

    print("~~~~~~~~ embedding chunks....")
    embedding_model = TextEmbedding(model_name=EMBEDDING_MODEL)
    vectors = [vector.tolist() for vector in tqdm(embedding_model.embed(texts), total=len(texts))]
    print("~~~~~~~~ embedding complete!")

    print("vectors count = ", len(vectors))

    if client.collection_exists(COLLECTION_NAME):
        print("deleting collection - ", COLLECTION_NAME)
        client.delete_collection(COLLECTION_NAME)

    print("creating collection - ", COLLECTION_NAME)
    client.create_collection(
        collection_name=COLLECTION_NAME,
        vectors_config=models.VectorParams(size=VECTOR_SIZE, distance=models.Distance.COSINE),
    )

    if len(all_chunks) != len(vectors):
        raise ValueError("chunks and vectors count do not match!!!")

    points = []
    for index in range(len(all_chunks)):
        chunk = all_chunks[index]
        vector = vectors[index]
        point = models.PointStruct(
            id=index,
            vector=vector,
            payload=chunk,
        )
        points.append(point)
    print("points count = ", len(points))

    client.upsert(
        collection_name=COLLECTION_NAME,
        points=points,
    )
    stored_client_count = client.count(COLLECTION_NAME)
    print("stored_client_count = ", stored_client_count)


if __name__ == "__main__":
    ingest()


# things to consider / check / todo
# 1. chunk size: try 1000 instead of 500 - more context per chunk, but ~3% of chunks go over the model's 512 token limit
# 2. link urls: keep only the link text in chunks - urls take up space and add little to search
# 3. chunk prefix: start each chunk with the article title instead of the file name
# 4. index location: "qdrant_data" depends on the folder we run from - use a fixed path, add it to .gitignore, keep it out of the submission zip
