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
    from amplify import one_hot, less_equal, greater_equal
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
    
    # マージン
    margin = 0
    # 各ブロックのノード数は bs+m 以下である (less_equal制約)
    constraint21 = amplify_sum(
        less_equal(amplify_sum(x[i,b] for i in range(N)), bs) for b in range(B)
    )
    
    # 各ブロックのノード数は bs-m 以上である (greater_equal制約)
    constraint22 = amplify_sum(
        greater_equal(amplify_sum(x[i,b] for i in range(N)), 1) for b in range(B)
    )

    # コスト関数
    # 同一ブロックに属するノード間のエッジ数を最大化する
    cost = -1.0 * amplify_sum(
        x[i, b] * x[j, b] for (i,j) in G.edges() for b in range(B)
    )
    
    # Model
    alpha = 10.0; beta = 10.0; gamma = 1.0
    # cst2 = constraint2
    cst2 = constraint21 + constraint22
    model = alpha*constraint1 + beta*(cst2) + gamma*cost

    ###########################################################################
    # Client
    client = FixstarsClient()
    client.token = "AE/gd0y09RhHp0H0EcefLvtxYhbwl7Nk0US"
    # client.parameters.timeout = timedelta(milliseconds=1000)  # ディフォルトタイムアウトは 10000 ms

    # Solver
    solve_start_time = time.time()  # ソルバの開始時間
    result = solve(model, client)
    # result = solve(model, client, filter_solution=False)
    # result = solve(model, client, sort_solution=False, filter_solution=False)
    solve_end_time = time.time()  # ソルバの終了時間

    if len(result) == 0:
        print("No solution found.")
        sys.exit(1)
    else:
        print("Solution found.")

    solution = result.best
    values = x.evaluate(result.best.values)
    energy = solution.objective
    print(f"Energy: {energy}")
    
    from QBMC_Verify import verify_qbmc_constraints
    
    report = verify_qbmc_constraints(values, bs=bs, tol=1e-6)
    
    print("shape (N,B)        :", report["shape"])
    print("binary_ok          :", report["binary_ok"])
    print("C1_onehot_ok       :", report["C1_onehot_ok"])
    print("C2_capacity_ok     :", report["C2_capacity_ok"])
    
    # もし違反があれば詳細を出力
    if not report["binary_ok"]:
        print("binary violations (i,b,val):", report["binary_violations"][:20], " ...")

    if not report["C1_onehot_ok"]:
        # 各ノード i の行和（= 割当数）。1 からズレている行を列挙
        print("one-hot violations (i, row_sum):", report["C1_violations"][:20], " ...")

    if not report["C2_capacity_ok"]:
        # 各ブロック b の列和（= 収容数）。bs を超えたブロックを列挙
        print("capacity violations (b, load, overflow):", report["C2_violations"][:20], " ...")

    # 便利：各ブロックの実収容数を確認
    print("block loads:", report["C2_block_loads"])