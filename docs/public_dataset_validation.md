# Public CSV dataset validation

## Dataset and preparation

Used the Iris dataset published by the [UCI Machine Learning Repository](https://archive.ics.uci.edu/dataset/53/iris). UCI describes it as 150 instances and five attributes (four measurements plus the plant class), with no source missing values. The source archive was downloaded from `https://archive.ics.uci.edu/static/public/53/iris.zip`; its SHA-256 was `d11fe30213d36434a0879aab7cb00ce3c812eb7ba2495874438abff7b7b762e9`.

The released `iris.data` file has no header row, so the test added the official variable names as the first CSV row: `sepal length`, `sepal width`, `petal length`, `petal width`, `class`. The resulting CSV was 4,757 bytes. Source and destination files stayed in a temporary directory outside the repository.

## Actual ingestion results

Ran the standalone ETL Studio CLI twice with a temporary SQLite destination and table `uci_iris_public`.

| Run | Read | Inserted | Rejected | Exact duplicates removed | Existing rows skipped | Status |
|---|---:|---:|---:|---:|---:|---|
| First | 150 | 147 | 0 | 3 | 0 | Success |
| Repeat | 150 | 0 | 0 | 3 | 147 | Success |

SQL `SELECT COUNT(*) FROM uci_iris_public` returned **147**. The 3 duplicate rows were detected and removed by the existing exact-row duplicate rule; the repeated run skipped all 147 previously loaded records. The database showed 48 setosa, 50 versicolor, and 49 virginica rows after deduplication.

Evidence: [`public-iris-results.json`](evidence/test_outputs/public-iris-results.json). This validates parsing, profiling, numeric/categorical handling, SQL-safe column normalization, insertion, SQL count verification, and repeat-run duplicate prevention on a public dataset. It does not verify MySQL/PostgreSQL or browser upload behavior.
