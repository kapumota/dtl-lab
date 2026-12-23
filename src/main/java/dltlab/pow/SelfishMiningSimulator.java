package dltlab.pow;

import java.util.Random;

/**
 * Simulador de selfish mining segun la maquina de estados de Eyal y Sirer (2014).
 * La ventaja de red de la estrategia corresponde al parametro gamma de ese articulo.
 */
public class SelfishMiningSimulator {
    private final SelfishMiningStrategy strategy;

    public SelfishMiningSimulator(SelfishMiningStrategy strategy) {
        this.strategy = strategy;
    }

    public MiningRewardMetrics simulate(HashPowerDistribution distribution, int rounds, long seed) {
        if (rounds < 1) {
            throw new IllegalArgumentException("La simulacion necesita al menos una ronda.");
        }

        Random random = new Random(seed);
        int privateLead = 0;
        int maxPrivateLead = 0;
        int privateBlocksMined = 0;
        int publicBlocksMined = 0;
        int attackerAccepted = 0;
        int honestAccepted = 0;
        int orphaned = 0;

        boolean race = false;

        for (int round = 0; round < rounds; round++) {
            boolean attackerMines = random.nextDouble() < distribution.attackerShare();
            if (attackerMines) {
                privateBlocksMined++;
                if (race) {
                    // El atacante extiende su rama publicada y gana los dos bloques.
                    attackerAccepted += 2;
                    orphaned++;
                    race = false;
                } else {
                    privateLead++;
                    maxPrivateLead = Math.max(maxPrivateLead, privateLead);
                }
                continue;
            }

            publicBlocksMined++;
            if (race) {
                // La fraccion gamma de la red honesta mina sobre la rama del atacante.
                if (random.nextDouble() < strategy.networkAdvantage()) {
                    attackerAccepted++;
                    honestAccepted++;
                } else {
                    honestAccepted += 2;
                }
                orphaned++;
                race = false;
                continue;
            }

            SelfishMiningState state = strategy.stateForLead(privateLead);
            if (state == SelfishMiningState.PUBLIC_CHAIN_AHEAD) {
                honestAccepted++;
            } else if (state == SelfishMiningState.PUBLIC_RACE) {
                // El desempate depende del siguiente bloque.
                race = true;
                privateLead = 0;
            } else if (privateLead == 2) {
                // Con ventaja dos publica toda la rama privada.
                attackerAccepted += 2;
                orphaned++;
                privateLead = 0;
            } else {
                attackerAccepted++;
                orphaned++;
                privateLead--;
            }
        }

        // Cierre de la simulacion finita. Cada bloque minado queda aceptado o huerfano.
        if (race) {
            if (random.nextDouble() < strategy.networkAdvantage()) {
                attackerAccepted++;
            } else {
                honestAccepted++;
            }
            orphaned++;
        }
        attackerAccepted += privateLead;

        int accepted = attackerAccepted + honestAccepted;
        int totalMined = privateBlocksMined + publicBlocksMined;
        double relativeRevenue = accepted == 0 ? 0.0 : attackerAccepted / (double) accepted;
        double orphanRate = totalMined == 0 ? 0.0 : orphaned / (double) totalMined;
        double expectedHonest = distribution.attackerShare();

        return new MiningRewardMetrics(
                distribution.attackerShare(),
                distribution.honestShare(),
                privateBlocksMined,
                publicBlocksMined,
                attackerAccepted,
                honestAccepted,
                orphaned,
                maxPrivateLead,
                expectedHonest,
                relativeRevenue,
                relativeRevenue,
                orphanRate,
                strategy.profitabilityThreshold()
        );
    }
}
