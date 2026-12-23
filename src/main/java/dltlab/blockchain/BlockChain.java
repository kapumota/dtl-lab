package dltlab.blockchain;

import dltlab.crypto.Hashing;
import dltlab.mempool.TransactionMempool;
import dltlab.transaction.Transaction;
import dltlab.transaction.TxValidator;
import dltlab.transaction.UTXO;
import dltlab.transaction.UTXOPool;

import java.util.ArrayList;
import java.util.Collection;
import java.util.Collections;
import java.util.HashSet;
import java.util.LinkedHashMap;
import java.util.List;
import java.util.Map;
import java.util.Set;

/** Mantiene una blockchain con forks y UTXO pool asociado a cada bloque reciente. */
public class BlockChain {
    public static final int CUT_OFF_AGE = 10;

    private final Map<String, BlockNode> nodes = new LinkedHashMap<>();
    private final TransactionMempool transactionPool = new TransactionMempool();
    private BlockNode maxHeightNode;

    private static class BlockNode {
        private final Block block;
        private final int height;
        private final UTXOPool utxoPool;

        private BlockNode(Block block, int height, UTXOPool utxoPool) {
            this.block = block;
            this.height = height;
            this.utxoPool = utxoPool;
        }
    }

    public BlockChain(Block genesisBlock) {
        if (genesisBlock.getPreviousBlockHash() != null) {
            throw new IllegalArgumentException("El bloque genesis no debe tener padre.");
        }
        if (genesisBlock.getDeclaredHeight() != 1 || !genesisBlock.hasValidHash() || !validCoinbase(genesisBlock)) {
            throw new IllegalArgumentException("La coinbase genesis no es valida.");
        }
        UTXOPool pool = new UTXOPool();
        addCoinbaseToPool(genesisBlock, pool);
        BlockNode genesis = new BlockNode(genesisBlock, 1, pool);
        nodes.put(Hashing.hex(genesisBlock.getHash()), genesis);
        maxHeightNode = genesis;
    }

    public Block getMaxHeightBlock() {
        return maxHeightNode.block;
    }

    public int getMaxHeight() {
        return maxHeightNode.height;
    }

    public UTXOPool getMaxHeightUTXOPool() {
        return new UTXOPool(maxHeightNode.utxoPool);
    }

    public TransactionMempool getTransactionPool() {
        return transactionPool;
    }

    public boolean addBlock(Block block) {
        if (block.getPreviousBlockHash() == null || !block.hasValidHash() || !validCoinbase(block)) {
            return false;
        }
        String blockId = Hashing.hex(block.getHash());
        if (nodes.containsKey(blockId)) {
            return false;
        }

        BlockNode parent = nodes.get(Hashing.hex(block.getPreviousBlockHash()));
        if (parent == null) {
            return false;
        }

        int newHeight = parent.height + 1;
        if (block.getDeclaredHeight() != newHeight || newHeight <= maxHeightNode.height - CUT_OFF_AGE) {
            return false;
        }

        TxValidator validator = new TxValidator(parent.utxoPool);
        Transaction[] accepted = validator.handleTxs(block.getTransactions().toArray(new Transaction[0]));
        if (accepted.length != block.getTransactions().size()) {
            return false;
        }

        UTXOPool newPool = validator.getUtxoPool();
        addCoinbaseToPool(block, newPool);
        BlockNode node = new BlockNode(block, newHeight, newPool);
        nodes.put(blockId, node);

        // A igual altura se conserva el bloque mas antiguo. Un bloque lateral no altera la mempool.
        if (newHeight > maxHeightNode.height) {
            BlockNode previousTip = maxHeightNode;
            maxHeightNode = node;
            updateTransactionPool(previousTip, node);
            pruneOldBlocks();
        }
        return true;
    }

    /** Devuelve a la mempool lo abandonado por una reorganizacion y retira lo confirmado o en conflicto. */
    private void updateTransactionPool(BlockNode oldTip, BlockNode newTip) {
        List<Block> abandoned = new ArrayList<>();
        List<Block> connected = new ArrayList<>();
        BlockNode left = oldTip;
        BlockNode right = newTip;
        while (left != right && (left != null || right != null)) {
            if (right == null || (left != null && left.height >= right.height)) {
                abandoned.add(0, left.block);
                left = parentOf(left);
            } else {
                connected.add(right.block);
                right = parentOf(right);
            }
        }
        for (Block block : abandoned) {
            block.getTransactions().forEach(transactionPool::add);
        }
        Set<UTXO> spent = new HashSet<>();
        for (Block block : connected) {
            for (Transaction tx : block.getTransactions()) {
                transactionPool.remove(tx);
                for (Transaction.Input input : tx.getInputs()) {
                    spent.add(new UTXO(input.getPreviousTxHash(), input.getOutputIndex()));
                }
            }
        }
        transactionPool.removeSpending(spent);
    }

    private BlockNode parentOf(BlockNode node) {
        byte[] parentHash = node.block.getPreviousBlockHash();
        return parentHash == null ? null : nodes.get(Hashing.hex(parentHash));
    }

    public void addTransaction(Transaction tx) {
        transactionPool.add(tx);
    }

    public Collection<Block> getKnownBlocks() {
        List<Block> blocks = new ArrayList<>();
        for (BlockNode node : nodes.values()) {
            blocks.add(node.block);
        }
        return Collections.unmodifiableList(blocks);
    }

    public boolean containsBlock(byte[] hash) {
        return nodes.containsKey(Hashing.hex(hash));
    }

    private static boolean validCoinbase(Block block) {
        Transaction coinbase = block.getCoinbase();
        if (coinbase == null || !coinbase.getInputs().isEmpty() || coinbase.getOutputs().size() != 1) {
            return false;
        }
        try {
            return coinbase.outputSum() == Block.COINBASE_REWARD;
        } catch (ArithmeticException | IllegalArgumentException error) {
            return false;
        }
    }

    private void addCoinbaseToPool(Block block, UTXOPool pool) {
        Transaction coinbase = block.getCoinbase();
        for (int i = 0; i < coinbase.getOutputs().size(); i++) {
            pool.addUTXO(new UTXO(coinbase.getHash(), i), coinbase.getOutputs().get(i));
        }
    }

    private void pruneOldBlocks() {
        int minHeight = maxHeightNode.height - CUT_OFF_AGE;
        nodes.entrySet().removeIf(entry -> entry.getValue().height < minHeight);
    }
}
