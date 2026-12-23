package dltlab;

import dltlab.blockchain.Block;
import dltlab.blockchain.BlockChain;
import dltlab.consensus.HonestNode;
import dltlab.crypto.Hashing;
import dltlab.mempool.MempoolConfig;
import dltlab.mempool.TransactionMempool;
import dltlab.pow.HashPowerDistribution;
import dltlab.pow.MiningRewardMetrics;
import dltlab.pow.SelfishMiningSimulator;
import dltlab.pow.SelfishMiningStrategy;
import dltlab.sharding.CrossShardStatus;
import dltlab.sharding.CrossShardTransfer;
import dltlab.sharding.ShardManager;
import dltlab.sharding.protocol.ProtocolContext;
import dltlab.transaction.Transaction;
import dltlab.transaction.TransactionSizeEstimator;
import dltlab.transaction.UTXO;
import dltlab.transaction.UTXOPool;
import dltlab.wallet.Wallet;

import java.nio.charset.StandardCharsets;
import java.util.List;
import java.util.Set;

/**
 * Regresiones de la auditoria del 15 de diciembre de 2026.
 * En el commit 2d74dc5 fallaban once de los trece casos. A05 y A10 ya pasaban y protegen los cambios
 * de mempool y selfish mining. Se ejecutan todos antes de informar el resultado.
 */
public final class AuditRegressionTest {
    private static int failures;

    private AuditRegressionTest() { }

    @FunctionalInterface
    private interface Check { void run() throws Exception; }

    public static void main(String[] args) {
        check("A01 mempool rechaza firma invalida", AuditRegressionTest::rejectsInvalidSignature);
        check("A02 mempool admite hija de padre pendiente", AuditRegressionTest::admitsChildOfPendingParent);
        check("A03 RBF retira descendientes", AuditRegressionTest::replacementRemovesDescendants);
        check("A04 RBF paga las fees de todo lo retirado", AuditRegressionTest::replacementPaysForDescendants);
        check("A05 eviction no deja hijas huerfanas", AuditRegressionTest::evictionRemovesDescendants);
        check("A06 bloque lateral no vacia la mempool", AuditRegressionTest::sideBlockKeepsMempool);
        check("A07 reorg devuelve transacciones abandonadas", AuditRegressionTest::reorgRestoresTransactions);
        check("A08 bloque retira gastos en conflicto", AuditRegressionTest::blockRemovesConflicts);
        check("A09 selfish mining coincide con Eyal y Sirer", AuditRegressionTest::selfishMiningMatchesClosedForm);
        check("A10 selfish mining conserva bloques", AuditRegressionTest::selfishMiningAccountsForAllBlocks);
        check("A11 rollback ante Error de la JVM", AuditRegressionTest::rollbackOnError);
        check("A12 total UTXO detecta desbordamiento", AuditRegressionTest::totalValueDetectsOverflow);
        check("A13 metrica de consenso coincide con lo enviado", AuditRegressionTest::proposalMatchesWhatWasSent);
        if (failures > 0) {
            System.err.println("Regresiones fallidas: " + failures);
            System.exit(1);
        }
        System.out.println("Las regresiones de auditoria pasaron correctamente.");
    }

    private static void check(String name, Check check) {
        try {
            check.run();
            System.out.println("PASS " + name);
        } catch (Throwable error) {
            failures++;
            System.out.println("FAIL " + name + " | " + error);
        }
    }

    private static void require(boolean condition, String message) {
        if (!condition) throw new AssertionError(message);
    }

    private static UTXO fund(UTXOPool pool, String seed, long value, Wallet owner) {
        UTXO utxo = new UTXO(Hashing.sha256(seed.getBytes(StandardCharsets.UTF_8)), 0);
        pool.addUTXO(utxo, new Transaction.Output(value, owner.getPublicKey()));
        return utxo;
    }

    private static TransactionMempool bounded(long vBytes) {
        return new TransactionMempool(new MempoolConfig(vBytes, 1L, true, true));
    }

    private static void rejectsInvalidSignature() {
        Wallet owner = new Wallet("a01-dueno");
        Wallet thief = new Wallet("a01-ladron");
        UTXOPool pool = new UTXOPool();
        UTXO utxo = fund(pool, "a01", 1_000_000L, owner);
        Transaction forged = new Transaction();
        forged.addInput(utxo.getTxHash(), 0);
        forged.addOutput(900_000L, thief.getPublicKey());
        forged.signInput(0, thief.getPrivateKey());
        forged.finalizeTransaction();
        TransactionMempool mempool = bounded(100_000L);
        require(!mempool.admit(forged, pool).accepted(), "Se admitio una firma ajena.");
        require(mempool.isEmpty(), "La mempool conserva la transaccion forjada.");
    }

    /** Padre, hija y reemplazo que comparten un UTXO confirmado. */
    private static final class Family {
        final Wallet owner = new Wallet("familia");
        final UTXOPool pool = new UTXOPool();
        final UTXO utxo = fund(pool, "familia", 1_000_000L, owner);
        final Transaction parent = owner.createSpend(utxo, pool.getOutput(utxo), owner.getPublicKey(), 800_000L, 5_000L);
        final Transaction child = owner.createSpend(new UTXO(parent.getHash(), 0), parent.getOutputs().get(0),
                owner.getPublicKey(), 500_000L, 50_000L);

        Transaction replacement(long fee) {
            return owner.createSpend(utxo, pool.getOutput(utxo), owner.getPublicKey(), 700_000L, fee);
        }
    }

    private static void admitsChildOfPendingParent() {
        Family f = new Family();
        TransactionMempool mempool = bounded(100_000L);
        require(mempool.admit(f.parent, f.pool).accepted(), "Padre rechazado.");
        require(mempool.admit(f.child, f.pool).accepted(), "Hija rechazada con el padre pendiente.");
    }

    private static void replacementRemovesDescendants() {
        Family f = new Family();
        TransactionMempool mempool = bounded(100_000L);
        mempool.add(f.parent);
        mempool.add(f.child);
        Transaction replacement = f.replacement(90_000L);
        require(mempool.admit(replacement, f.pool).accepted(), "Reemplazo valido rechazado.");
        require(!mempool.contains(f.parent) && !mempool.contains(f.child), "Quedo una transaccion imposible de confirmar.");
        require(mempool.size() == 1, "La mempool debe conservar solo el reemplazo.");
    }

    private static void replacementPaysForDescendants() {
        Family f = new Family();
        TransactionMempool mempool = bounded(100_000L);
        mempool.add(f.parent);
        mempool.add(f.child);
        // Supera la fee del padre (5000), pero no la del conjunto retirado (55000).
        require(!mempool.admit(f.replacement(20_000L), f.pool).accepted(), "El reemplazo no compensa las fees retiradas.");
        require(mempool.contains(f.parent) && mempool.contains(f.child), "Un rechazo no debe modificar la mempool.");
    }

    private static void evictionRemovesDescendants() {
        Family f = new Family();
        UTXO other = fund(f.pool, "a05-otra", 1_000_000L, f.owner);
        Transaction rich = f.owner.createSpend(other, f.pool.getOutput(other), f.owner.getPublicKey(), 100_000L, 300_000L);
        long size = TransactionSizeEstimator.virtualSize(f.parent) + TransactionSizeEstimator.virtualSize(f.child)
                + TransactionSizeEstimator.virtualSize(rich) - 1;
        TransactionMempool mempool = bounded(size);
        mempool.add(f.parent);
        mempool.add(f.child);
        require(mempool.admit(rich, f.pool).accepted(), "La transaccion de mayor fee rate debe entrar.");
        require(!mempool.contains(f.child) || mempool.contains(f.parent), "La hija quedo sin su padre.");
    }

    private static Transaction spendGenesis(BlockChain chain, Wallet miner, long amount) {
        UTXOPool pool = chain.getMaxHeightUTXOPool();
        UTXO coinbase = pool.getAllUTXO().iterator().next();
        return miner.createSpend(coinbase, pool.getOutput(coinbase), miner.getPublicKey(), amount, 1_000L);
    }

    private static void sideBlockKeepsMempool() {
        Wallet miner = new Wallet("a06");
        Block genesis = new Block(null, miner.getPublicKey(), List.of(), 1);
        BlockChain chain = new BlockChain(genesis);
        Transaction tx = spendGenesis(chain, miner, 1_000_000L);
        chain.addTransaction(tx);
        require(chain.addBlock(new Block(genesis.getHash(), miner.getPublicKey(), List.of(), 2)), "Bloque principal rechazado.");
        require(chain.addBlock(new Block(genesis.getHash(), miner.getPublicKey(), List.of(tx), 2)), "Bloque lateral rechazado.");
        require(chain.getTransactionPool().contains(tx), "La transaccion no esta confirmada en la cadena principal.");
    }

    private static void reorgRestoresTransactions() {
        Wallet miner = new Wallet("a07");
        Block genesis = new Block(null, miner.getPublicKey(), List.of(), 1);
        BlockChain chain = new BlockChain(genesis);
        Transaction tx = spendGenesis(chain, miner, 1_000_000L);
        chain.addTransaction(tx);
        require(chain.addBlock(new Block(genesis.getHash(), miner.getPublicKey(), List.of(tx), 2)), "Bloque A2 rechazado.");
        require(!chain.getTransactionPool().contains(tx), "Una transaccion confirmada sigue pendiente.");
        Block b2 = new Block(genesis.getHash(), miner.getPublicKey(), List.of(), 2);
        require(chain.addBlock(b2), "Bloque B2 rechazado.");
        require(chain.addBlock(new Block(b2.getHash(), miner.getPublicKey(), List.of(), 3)), "Bloque B3 rechazado.");
        require(chain.getMaxHeight() == 3, "No hubo reorganizacion.");
        require(chain.getTransactionPool().contains(tx), "La reorganizacion perdio una transaccion valida.");
    }

    private static void blockRemovesConflicts() {
        Wallet miner = new Wallet("a08");
        Block genesis = new Block(null, miner.getPublicKey(), List.of(), 1);
        BlockChain chain = new BlockChain(genesis);
        Transaction confirmed = spendGenesis(chain, miner, 1_000_000L);
        Transaction conflicting = spendGenesis(chain, miner, 2_000_000L);
        chain.addTransaction(conflicting);
        require(chain.addBlock(new Block(genesis.getHash(), miner.getPublicKey(), List.of(confirmed), 2)), "Bloque rechazado.");
        require(!chain.getTransactionPool().contains(conflicting), "Queda un gasto que ya no puede confirmarse.");
    }

    /** Ingreso relativo de Eyal y Sirer, Majority is not Enough, ecuacion 8. */
    private static double closedForm(double a, double g) {
        return (a * (1 - a) * (1 - a) * (4 * a + g * (1 - 2 * a)) - a * a * a)
                / (1 - a * (1 + (2 - a) * a));
    }

    private static void selfishMiningMatchesClosedForm() {
        for (double gamma : new double[]{0.0, 0.5, 0.6, 1.0}) {
            for (double alpha : new double[]{0.10, 0.20, 0.30, 0.35, 0.40}) {
                double observed = new SelfishMiningSimulator(new SelfishMiningStrategy(gamma))
                        .simulate(HashPowerDistribution.fromAttackerShare(alpha), 2_000_000, 2026L).relativeRevenue();
                double expected = closedForm(alpha, gamma);
                require(Math.abs(observed - expected) < 0.005,
                        "alpha=" + alpha + " gamma=" + gamma + " observado=" + observed + " esperado=" + expected);
            }
        }
    }

    private static void selfishMiningAccountsForAllBlocks() {
        for (int rounds = 1; rounds <= 400; rounds++) {
            MiningRewardMetrics m = new SelfishMiningSimulator(new SelfishMiningStrategy(0.5))
                    .simulate(HashPowerDistribution.fromAttackerShare(0.4), rounds, rounds);
            require(m.attackerAcceptedBlocks() + m.honestAcceptedBlocks() + m.orphanedBlocks() == rounds,
                    "Bloques sin contabilizar con rondas=" + rounds);
        }
    }

    private static void rollbackOnError() {
        for (ProtocolContext.FailurePoint target : ProtocolContext.FailurePoint.values()) {
            Wallet alice = new Wallet("a11-alice");
            Wallet bob = new Wallet("a11-bob");
            boolean[] armed = {true};
            ShardManager.Setup setup = new ShardManager.Setup(2, 4, 3, point -> {
                if (armed[0] && point == target) throw new StackOverflowError("fallo simulado");
            });
            UTXO utxo = new UTXO(Hashing.sha256("a11".getBytes(StandardCharsets.UTF_8)), 0);
            setup.addInitialUtxo(0, utxo, new Transaction.Output(100L, alice.getPublicKey()));
            ShardManager manager = setup.start();
            CrossShardTransfer transfer = new CrossShardTransfer(0, 1, utxo, 60L, bob.getPublicKey()).sign(alice.getPrivateKey());
            manager.beginAtomicTransfer(transfer, 5);
            boolean propagated = false;
            try {
                manager.commitAtomicTransfer(transfer.id());
            } catch (StackOverflowError error) {
                propagated = true;
            }
            require(propagated, "El Error debe llegar al llamador.");
            long total = manager.getShard(0).getUtxoPool().totalValue() + manager.getShard(1).getUtxoPool().totalValue();
            require(total == 100L, target + " dejo un valor total de " + total + " en lugar de 100.");
            require(manager.getShard(0).isLocked(utxo.key()), target + " perdio el bloqueo previo.");
            require(manager.getSession(transfer.id()).status() == CrossShardStatus.RECEIPT_DELIVERED,
                    target + " no restauro la sesion.");
            armed[0] = false;
            require(manager.commitAtomicTransfer(transfer.id()), target + " impide reintentar.");
        }
    }

    private static void totalValueDetectsOverflow() {
        Wallet owner = new Wallet("a12");
        UTXOPool pool = new UTXOPool();
        fund(pool, "a12-1", Long.MAX_VALUE, owner);
        fund(pool, "a12-2", 1L, owner);
        try {
            long total = pool.totalValue();
            throw new AssertionError("El total desbordo en silencio: " + total);
        } catch (ArithmeticException expected) {
            // Resultado requerido.
        }
    }

    private static void proposalMatchesWhatWasSent() {
        Wallet owner = new Wallet("a13");
        UTXOPool pool = new UTXOPool();
        UTXO utxo = fund(pool, "a13", 10_000L, owner);
        Transaction tx = owner.createSpend(utxo, pool.getOutput(utxo), owner.getPublicKey(), 1_000L, 100L);
        HonestNode node = new HonestNode(3, 1.0);
        node.setNodeId(0);
        node.setFollowees(new boolean[]{false, true, true});
        node.setPendingTransactions(Set.of(tx));
        node.beginRound(1);
        require(node.sendToFollower(1).equals(node.sendToFollowers()),
                "La metrica de la penultima ronda usa una propuesta que nadie recibio.");
    }
}
