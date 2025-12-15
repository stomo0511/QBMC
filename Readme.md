# ブロック化のQUBO定式化
## 目的
疎行列データから作成された隣接グラフを、指定されたブロックサイズ$bs$で分割する。
ブロック内のノードは出来るだけ接続しているように分割する。
ここで、ノード数 $N$、ブロック数を $B=N/bs$ とする。

## 変数
$x_{i,b} \; ( i=1,\ldots,N , b=1,\ldots,B )$ は、ノード $i$ がブロック $b$ に属する時に 1、それ以外で 0 を取る2値変数である。
変数の総数は $N B$。

- Amplify SDK 記述
```
gen = VariableGenerator()
x = gen.array("Binary", shape=(N, B))
```

- QUBO++ 記述
```
auto x = qbpp::var("x", N, B);
```

- Jij 記述
```
import jijmodeling as jm
x = jm.BinaryVar("x", shape=(N, B))
```

## 制約関数
### 制約1: すべてのノードはいずれかのブロックに属する
- 制約
$$
  \forall i \in \{ 1,\ldots, N \}, \;\; \sum_{b=1}^{B} x_{i,b} = 1
$$
<!-- - ペナルティ関数
$$
 \sum_{i=1}^{N} \left( \sum_{b=1}^{B} x_{i,b} -1  \right)^2 = 0
$$ -->

- Amplify SDK 記述
```
constraint1 = one_hot(x, axis=1)
```

- QUBO++ 記述
```
auto const1 = qbpp::sum(
        (qbpp::vector_sum(x) == 1)
    );
```

注）列方向の one-hot 制約の場合は、
```
(qbpp::vector_sum(transpose(x)) == 1)
```

- 制約1の最大値 $O(NB^2)$

### 制約2: それぞれのブロックに属するノードの総数は 1 以上 $bs$ 以下である
- 制約
$$
 \forall b \in \{ 1,\ldots, B \} , \;\; 1 \leq \sum_{i=1}^{N} x_{i,b} \leq bs
$$
ここで、ブロックサイズ $bs=N/B$ である。

<!-- - ペナルティ関数
$$
 \sum_{b=1}^{B} \left( \sum_{i=1}^{N} x_{i,b} \leq bs \right)^2
$$ -->

- Amplify SDK 記述
```
constraint21 = amplify_sum(
        less_equal(amplify_sum(x[i,b] for i in range(N)), bs) for b in range(B)
    )

constraint22 = amplify_sum(
        greater_equal(amplify_sum(x[i,b] for i in range(N)), 1) for b in range(B)
    )
```
- QUBO++記述
```
qbpp::Expr const2 = 0;
    for (size_t b = 0; b < B; ++b) {
        qbpp::Expr col_sum = 0;
        for (size_t i = 0; i < N; ++i)
            col_sum = col_sum + x[i][b];
        const2 = const2 + (1 <= col_sum <= bs);
    }
```
QUBO++の不等式制約は上限、下限の両方を設定する必要がある


- 制約2の最大値 $O(B (bs)^2) = O(N^2 /B)$

## コスト関数
$E$ をエッジ集合とし、ノード $u$、$v$ が接続関係にあるとき、$( u, v ) \in E$ と表す。
ブロック$b$内のノードが接続関係にあるとき、
$$
 \sum_{(u,v) \in E} x_{u,b} x_{v,b}
$$
は最大値を取る。
これより、以下をコスト関数とする。
$$
  {-} \sum_{b=1}^B \sum_{(u,v) \in E} x_{u,b} x_{v,b}
$$

- Amplify SDK 記述
```
 cost = -1.0 * amplify_sum(
        x[i, b] * x[j, b] for (i,j) in G.edges() for b in range(B)
    )
```
ここで、G.edges()は隣接グラフGのエッジ集合を表す。

- QUBO++ 記述
```
qbpp::Expr cost = 0;
    for (size_t b = 0; b < B; ++b) {
        for (auto [ei, ei_end] = edges(G); ei != ei_end; ++ei) {
            auto u = source(*ei, G);
            auto v = target(*ei, G);

            cost += - x[u][b] * x[v][b];
        }
    }
```
ここで、edges(G)は隣接グラフGのエッジ集合を表す。

- コスト関数の最大値 $|E|$（最小値は $-|E|$）

## QUBO
$$
 E = \alpha \text{const1} + \beta \text{const2} + \gamma \text{cost}
$$

Amplify では、$\alpha = 1, \beta = 1, \gamma = 1$ で解が得られるが、
QUBO++ では、$\alpha, \beta > \gamma$ としなければ、制約違反となった。

## Weight $\alpha$, $\beta$, $\gamma$
$\alpha$、$\beta$ は２つの制約のウェイト。
- これが大きすぎると
ソルバは制約違反を回避できるが、数値的に巨大な係数を扱うことになり、数値的な不安定性、ソルバの枝刈り効率の低下の恐れがある
- これが小さすぎると
制約違反してもコストが小さい解が「最適解」として出力される

### 制約関数のウェイトの設定方針
コスト関数の最大値 $|E|$ は、すべてのノードが同じブロックに属する場合に得られる。

「制約違反1回のペナルティ $\geq$ コスト改善の最大値」

としておけば、制約違反によってコストが改善しても、その利益を上回るべナルティが課せられるため、制約を満たす解が得られる。

実際には、$\alpha, \beta = c \times |E|$ とした、ここで安全係数 $1 \leq c \leq 2$ とする。