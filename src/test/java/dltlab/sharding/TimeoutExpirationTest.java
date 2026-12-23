package dltlab.sharding;

import dltlab.transaction.Transaction;
import dltlab.transaction.UTXO;
import dltlab.wallet.Wallet;

/** Regression test for round-driven timeout, terminal status, and source-fund release. */
public final class TimeoutExpirationTest {
    private TimeoutExpirationTest() { }

    public static void main(String[] args) {
        Wallet owner = new Wallet("timeout-test-owner");
        UTXO source = new UTXO(new byte[] {81, 17, 4}, 0);
        ShardManager.Setup setup = new ShardManager.Setup(2, 4, 3);
        setup.addInitialUtxo(0, source, new Transaction.Output(100, owner.getPublicKey()));
        ShardManager manager = setup.start();
        CrossShardTransfer transfer = new CrossShardTransfer(0, 1, source, 40,
                owner.getPublicKey()).sign(owner.getPrivateKey());

        CrossShardSession session = manager.beginAtomicTransfer(transfer, 2);
        int deadline = session.timeoutRound();
        check(manager.getShard(0).isLocked(source.key()), "begin must lock the source UTXO");
        manager.advanceRounds(deadline - manager.getCurrentRound());
        check(manager.getSession(transfer.id()).status() == CrossShardStatus.RECEIPT_CREATED,
                "expiration must not occur at timeoutRound itself");
        check(manager.getShard(0).isLocked(source.key()), "source remains locked at the deadline");

        manager.advanceRounds(manager.getSession(transfer.id()).timeoutRound()
                - manager.getCurrentRound() + 1);
        CrossShardSession expired = manager.getSession(transfer.id());
        check(expired.status() == CrossShardStatus.TIMED_OUT,
                "crossing timeoutRound must produce the Aborted/TIMED_OUT terminal outcome");
        check(!manager.getShard(0).isLocked(source.key()), "timeout must release the source lock");
        check(manager.getShard(0).getUtxoPool().contains(source),
                "timeout must preserve the source funds in the source shard");
        check(manager.getShard(1).getUtxoPool().size() == 0,
                "timeout before commit must not credit the destination");
        System.out.println("PASS timeout expiration: terminal=TIMED_OUT, source unlocked and funds preserved");
    }

    private static void check(boolean condition, String message) {
        if (!condition) throw new AssertionError(message);
    }
}
