# Математика многошаговой сборки: N одинаковых камней последовательно объединяются.
# При Δg=0: leech *= 1.38, blood *= 1.09 -> Power *= 1.5042 за каждое combine.
# N камней стоимости C каждый: итоговая стоимость N*C, Power = P_single * 1.5042^(N-1).
# Growth = ln(P)/ln(N*C). Сравниваем с одним рецептом стоимости N*C.

import math

# Встроенный рецепт 4194304: Power=1.9223e4, grade=19 (g20)
C_single = 4194304
P_single = 1.9223e4
grade_single = 19

print("Последовательная сборка N одинаковых камней:")
print(f"{'N':>3} {'стоимость':>12} {'Power':>12} {'Growth':>9} {'vs 1 рецепт':>12}")
for N in range(2, 16):
    total_cost = C_single * N
    # N-1 объединений равных камней (Δg=0)
    P = P_single * (1.38 * 1.09) ** (N - 1)
    gr = math.log(P) / math.log(total_cost)
    # один рецепт той же стоимости (аппроксимация Growth~0.647)
    P_one = total_cost ** 0.647
    ratio = P / P_one
    print(f"{N:>3} {total_cost:>12} {P:>12.4e} {gr:>9.6f} {ratio:>11.2f}x")

print("\nТо же для рецепта 3070075 (Power=1.5744e4, g20):")
C2, P2 = 3070075, 1.5744e4
for N in [2, 4, 8, 10, 16, 20]:
    tc = C2 * N
    P = P2 * 1.5042 ** (N-1)
    gr = math.log(P) / math.log(tc)
    print(f"  N={N:>2} cost={tc:>10} Power={P:.4e} Growth={gr:.6f}")

print("\nВывод: при N=10 копий 4M -> стоимость 42M, Growth значительно выше 0.647.")
print("Это потому что combine равных камней даёт мультипликативный рост 1.5x за шаг,")
print("а не аддитивный как в дереве рецепта из базовых m.")
