import networkx as nx

#####################################################################
# Matrix Market 形式のファイルを読み込み、隣接グラフ（無向グラフ）を作成する
def Read_MM_UD( file_name ):

    G = nx.Graph()  # 無向グラフ (Undirected Graph)

    with open(file_name, 'r') as f:
        # コメント行をスキップし、最初の非コメント行でサイズを読み取る
        for line in f:
            if line.startswith('%'):
                continue
            row_size, col_size, num_elements = map(int, line.strip().split())
            break

        if int(row_size) != int(col_size):
            print('Error: The matrix is not square')

        G.add_nodes_from(range(row_size))

        for line in f:
            parts = line.strip().split()
            if len(parts) == 3:
                row, col, val = int(parts[0]), int(parts[1]), float(parts[2])

                # 下三角成分のみを読み込む
                if row > col:
                    G.add_edge(col-1, row-1, weight=val)
    return G

#####################################################################
# グラフの最大次数のカウント
def Count_MaxDegree(G):
    degrees = G.degree()  # 各ノードの次数を取得
    highest_degree = max(degrees, key=lambda x: x[1])  # 最大次数の取得
    return highest_degree

#####################################################################
# Incompatible Node のカウント
def Count_Incompatible_Nodes(G):
    inode_count = 0
    for node in G.nodes():
        # ノードに接続されている隣接ノードのリスト
        neighbors = list(G.neighbors(node))
        total_edges = len(neighbors)  # 隣接ノードの数 = エッジ数
        out_edges = 0  # 流出辺数

        # ノードと隣接ノードとのエッジ方向を決める
        for neighbor in neighbors:
            if node < neighbor:  # node → neighbor
                out_edges += 1  # 流出辺としてカウント
        
        if out_edges == total_edges:
            inode_count += 1

    return inode_count

#####################################################################
# Profile のカウント
def Count_Profile(G):
    profile = 0
    for node in G.nodes():
        neighbors = list(G.neighbors(node))
        
        # ノード番号が小さい方から大きい方にエッジを向ける
        # ノードより大きい隣接ノードがあればその最大値を取得、なければnode自身を使用
        larger_neighbors = [neighbor for neighbor in neighbors if neighbor > node]
        maxN = max(larger_neighbors) if larger_neighbors else node

        profile += maxN - node
    return profile