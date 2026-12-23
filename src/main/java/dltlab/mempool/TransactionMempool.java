package dltlab.mempool;

import dltlab.crypto.Hashing;
import dltlab.transaction.FeeCalculator;
import dltlab.transaction.FeeRate;
import dltlab.transaction.Transaction;
import dltlab.transaction.TransactionSizeEstimator;
import dltlab.transaction.TxValidator;
import dltlab.transaction.UTXO;
import dltlab.transaction.UTXOPool;

import java.util.ArrayList;
import java.util.Collection;
import java.util.HashSet;
import java.util.LinkedHashMap;
import java.util.List;
import java.util.Map;
import java.util.Set;

/** Mempool global: transacciones pendientes antes de ser minadas. */
public class TransactionMempool {
    private final Map<String, Transaction> transactions = new LinkedHashMap<>();
    private final Map<String, Long> arrivalOrderById = new LinkedHashMap<>();
    private final MempoolConfig config;
    private final RbfPolicy rbfPolicy;
    private final EvictionPolicy evictionPolicy;
    private long arrivalCounter = 0L;

    public TransactionMempool() {
        this(MempoolConfig.unbounded(), new RbfPolicy(), new LowestFeeRateEvictionPolicy());
    }

    public TransactionMempool(MempoolConfig config) {
        this(config, new RbfPolicy(), new LowestFeeRateEvictionPolicy());
    }

    public TransactionMempool(MempoolConfig config, RbfPolicy rbfPolicy, EvictionPolicy evictionPolicy) {
        this.config = config;
        this.rbfPolicy = rbfPolicy;
        this.evictionPolicy = evictionPolicy;
    }

    public void add(Transaction tx) {
        transactions.put(tx.id(), tx);
        arrivalOrderById.putIfAbsent(tx.id(), arrivalCounter++);
    }

    /**
     * Admite una transaccion que gasta salidas confirmadas o creadas por otra transaccion pendiente.
     * El rechazo no modifica la mempool. El reemplazo y la eviction retiran tambien a los descendientes.
     */
    public MempoolAdmissionResult admit(Transaction tx, UTXOPool pool) {
        if (transactions.containsKey(tx.id())) {
            return MempoolAdmissionResult.rejected("Transaccion rechazada porque ya esta en la mempool.");
        }
        UTXOPool available = withPendingOutputs(pool);
        long fee = FeeCalculator.fee(tx, available);
        if (fee == Long.MIN_VALUE) {
            return MempoolAdmissionResult.rejected("Transaccion rechazada porque gasta un UTXO desconocido.");
        }
        if (!new TxValidator(available).isValidTx(tx)) {
            return MempoolAdmissionResult.rejected("Transaccion rechazada por firma o saldo invalido.");
        }

        FeeRate feeRate = FeeCalculator.feeRate(tx, available);
        if (!feeRate.isAtLeast(config.minRelayFeeRateSatsPerVByte())) {
            return MempoolAdmissionResult.rejected("Transaccion rechazada por fee rate menor al minimo de relay.");
        }

        Map<String, Transaction> snapshotTransactions = new LinkedHashMap<>(transactions);
        Map<String, Long> snapshotArrival = new LinkedHashMap<>(arrivalOrderById);

        List<Transaction> conflicts = rbfPolicy.findConflicts(tx, transactions.values());
        List<Transaction> replaced = withDescendants(conflicts);
        if (!conflicts.isEmpty()) {
            if (!config.rbfEnabled()) {
                return MempoolAdmissionResult.rejected("Transaccion rechazada por conflicto y RBF desactivado.");
            }
            if (spendsOutputOf(tx, replaced)) {
                return MempoolAdmissionResult.rejected("Transaccion rechazada porque depende de una transaccion que reemplaza.");
            }
            if (!rbfPolicy.canReplace(tx, replaced, available)) {
                return MempoolAdmissionResult.rejected("Transaccion rechazada porque no mejora fee y fee rate del conflicto.");
            }
            replaced.forEach(this::remove);
        }

        add(tx);
        List<Transaction> evictedTransactions = applyEvictionIfNeeded(tx, available);
        if (!transactions.containsKey(tx.id())) {
            transactions.clear();
            transactions.putAll(snapshotTransactions);
            arrivalOrderById.clear();
            arrivalOrderById.putAll(snapshotArrival);
            return MempoolAdmissionResult.rejected("Transaccion rechazada porque no sobrevive a la eviction por bajo fee rate.");
        }

        if (!conflicts.isEmpty()) {
            Transaction single = conflicts.size() == 1 ? conflicts.get(0) : null;
            List<Transaction> allRemoved = new ArrayList<>(replaced);
            allRemoved.addAll(evictedTransactions);
            return MempoolAdmissionResult.acceptedWithReplacement("Transaccion aceptada por RBF con fee rate superior.", allRemoved, single);
        }

        if (!evictedTransactions.isEmpty()) {
            return MempoolAdmissionResult.acceptedWithEvictions("Transaccion aceptada y se descartaron transacciones de bajo fee rate.", evictedTransactions);
        }
        return MempoolAdmissionResult.accepted("Transaccion aceptada en mempool.");
    }

    /** Retira las transacciones que gastan alguna salida ya consumida en la cadena, junto con sus descendientes. */
    public List<Transaction> removeSpending(Set<UTXO> spent) {
        List<Transaction> conflicts = new ArrayList<>();
        for (Transaction tx : transactions.values()) {
            for (Transaction.Input input : tx.getInputs()) {
                if (spent.contains(new UTXO(input.getPreviousTxHash(), input.getOutputIndex()))) {
                    conflicts.add(tx);
                    break;
                }
            }
        }
        List<Transaction> removed = withDescendants(conflicts);
        removed.forEach(this::remove);
        return removed;
    }

    private UTXOPool withPendingOutputs(UTXOPool confirmed) {
        UTXOPool available = new UTXOPool(confirmed);
        for (Transaction pending : transactions.values()) {
            byte[] hash = pending.getHash();
            for (int i = 0; i < pending.getOutputs().size(); i++) {
                available.addUTXO(new UTXO(hash, i), pending.getOutputs().get(i));
            }
        }
        return available;
    }

    private static boolean spendsOutputOf(Transaction tx, Collection<Transaction> parents) {
        Set<String> parentIds = new HashSet<>();
        for (Transaction parent : parents) {
            parentIds.add(parent.id());
        }
        for (Transaction.Input input : tx.getInputs()) {
            if (parentIds.contains(Hashing.hex(input.getPreviousTxHash()))) {
                return true;
            }
        }
        return false;
    }

    private List<Transaction> withDescendants(Collection<Transaction> roots) {
        Map<String, Transaction> found = new LinkedHashMap<>();
        for (Transaction root : roots) {
            found.put(root.id(), root);
        }
        boolean changed = !found.isEmpty();
        while (changed) {
            changed = false;
            for (Transaction tx : transactions.values()) {
                if (!found.containsKey(tx.id()) && spendsOutputOf(tx, found.values())) {
                    found.put(tx.id(), tx);
                    changed = true;
                }
            }
        }
        return new ArrayList<>(found.values());
    }

    public void remove(Transaction tx) {
        transactions.remove(tx.id());
        arrivalOrderById.remove(tx.id());
    }

    public Collection<Transaction> getAll() {
        return List.copyOf(transactions.values());
    }

    public boolean contains(Transaction tx) {
        return transactions.containsKey(tx.id());
    }

    public int size() {
        return transactions.size();
    }

    public boolean isEmpty() {
        return transactions.isEmpty();
    }

    public long virtualSize() {
        long total = 0L;
        for (Transaction tx : transactions.values()) {
            total += TransactionSizeEstimator.virtualSize(tx);
        }
        return total;
    }

    public List<Transaction> asList() {
        return new ArrayList<>(transactions.values());
    }

    private List<Transaction> applyEvictionIfNeeded(Transaction candidate, UTXOPool pool) {
        if (!config.evictionEnabled() || virtualSize() <= config.maxMempoolVBytes()) {
            return List.of();
        }

        List<MempoolEntry> entries = new ArrayList<>();
        for (Transaction current : transactions.values()) {
            entries.add(MempoolEntry.from(current, pool, arrivalOrderById.getOrDefault(current.id(), Long.MAX_VALUE)));
        }

        List<Transaction> chosen = new ArrayList<>();
        for (MempoolEntry eviction : evictionPolicy.chooseEvictions(entries, config.maxMempoolVBytes())) {
            chosen.add(eviction.transaction());
        }
        List<Transaction> evictedTransactions = new ArrayList<>();
        for (Transaction removed : withDescendants(chosen)) {
            remove(removed);
            if (!removed.id().equals(candidate.id())) {
                evictedTransactions.add(removed);
            }
        }
        return evictedTransactions;
    }
}
