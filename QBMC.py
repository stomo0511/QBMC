# QUBO formulated Blocking 2025/09/05
# 完成 2025/*/*

if __name__ == "__main__":
    import sys, time
    import numpy as np

    args = sys.argv

    if len(args) < 3:
        print(f"Usage: python3 {args[0]} <matrix file_name> <block size>")
        sys.exit(1)

    f_path = args[1]   # matrix file path
    bs = int(args[2])  # block size

    from Tools import Read_MM_UD

    # MM形式の行列データを読み込んで、隣接グラフ（無向グラフ）を作成する
    G = Read_MM_UD(f_path)  # G: Undirected Graph (networkx) for florida

    N = G.number_of_nodes() # N: Number of nodes
    E = G.number_of_edges() # E: Number of edges
    print(f"Number of nodes = {N}, Number of edges = {E}")

    B = (N // bs) if N % bs == 0 else (N // bs + 1)
    print(f"Block size = {bs}, Number of blocks = {B}\n")
    
    ###########################################################################
    # QUBO formulation
    from amplify import VariableGenerator
    from amplify import one_hot, less_equal
    from amplify import sum as amplify_sum
    from amplify import FixstarsClient, solve
    from datetime import timedelta

    # Define decision variables: x
    gen = VariableGenerator()
    x = gen.array("Binary", shape=(N, B))
    
    # 制約関数
    # すべてのノードはいずれかのブロックに属する (one-hot制約)
    constraint1 = one_hot(x, axis=1)

    # 各ブロックのノード数は bs 以下である (less_equal制約)
    constraint2 = amplify_sum(
        less_equal(amplify_sum(x[i,b] for i in range(N)), bs) for b in range(B)
    )

    # コスト関数
    # 同一ブロックに属するノード間のエッジ数を最大化する
    cost = -1.0 * amplify_sum(
        x[i, b] * x[j, b] for (i,j) in G.edges() for b in range(B)
    )
    
    # Model
    alpha = 1.0; beta = 1.0; gamma = 1.0
    model = alpha*constraint1 + beta*constraint2 + gamma*cost

    ###########################################################################
    # Client
    client = FixstarsClient()
    client.token = "AE/EZTrdrefUVEMTO67PvovvQVDNxbQrIkK"
    # client.parameters.timeout = timedelta(milliseconds=1000)  # ディフォルトタイムアウトは 10000 ms

    # Solver
    solve_start_time = time.time()  # ソルバの開始時間
    result = solve(model, client, sort_solution=False, filter_solution=False)
    solve_end_time = time.time()  # ソルバの開始時間

    if len(result) == 0:
        print("No solution found.")
        sys.exit(1)
    else:
        print("Solution found.")

    solution = result.best
    values = x.evaluate(result.best.values)
    energy = solution.objective
    print(f"Energy: {energy}")
    print(values)
    
    for j in range(B):
        idx = np.where(values[:,j]==1)[0]
        print(f"Col. {j}: {", ".join(map(str, idx))}")

    col_sum = np.sum(values, axis=0)
    print(f"# of nodes in each block: {col_sum}")
    
    total_sum = np.sum(col_sum)
    print(f"Total # of nodes in all blocks: {total_sum}\n")