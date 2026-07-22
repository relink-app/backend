from text_similarity import SimilarityCalculator

# This will not work because it needs new csv files that contains pull request id as "ID" column
sc = SimilarityCalculator(
    pr_src="data/largest_pr.csv", issue_src="data/largest_issue.csv", model_path="GoogleNews-vectors-negative300.bin.gz"
)

sc.generate_top_sims_csv("top_sims_30k.csv")
