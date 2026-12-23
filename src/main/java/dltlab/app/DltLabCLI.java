package dltlab.app;

import dltlab.security.Attack;
import dltlab.security.AttackResult;
import dltlab.security.CrossShardReplayAttack;
import dltlab.security.CrossShardTimeoutAttack;
import dltlab.security.DoubleSpendAttack;
import dltlab.security.InvalidSignatureAttack;

/** Punto de entrada de linea de comandos. */
public class DltLabCLI {
    public static void main(String[] args) {
        if (args.length == 0 || (args.length >= 2 && args[0].equals("demo") && args[1].equals("full"))) {
            new DemoRunner().runFullDemo();
            return;
        }

        if (args.length >= 2 && args[0].equals("demo") && args[1].equals("mempool")) {
            new DemoRunner().runMempoolEconomicsOnly();
            return;
        }

        if (args.length >= 2 && args[0].equals("demo") && args[1].equals("mev")) {
            new DemoRunner().runMevOnly();
            return;
        }

        if (args.length >= 2 && args[0].equals("demo") && args[1].equals("defi")) {
            new DemoRunner().runDefiMevOnly();
            return;
        }

        if (args.length >= 2 && args[0].equals("demo") && args[1].equals("consensus")) {
            new DemoRunner().runConsensusOnly();
            return;
        }

        if (args.length >= 2 && args[0].equals("demo") && args[1].equals("adversarial")) {
            new DemoRunner().runAdversarialNetworkOnly();
            return;
        }

        if (args.length >= 2 && args[0].equals("demo") && args[1].equals("sharding")) {
            new DemoRunner().runShardingOnly();
            return;
        }

        if (args[0].equals("verify")) {
            new DemoRunner().runVerificationOnly();
            return;
        }

        if (args[0].equals("security")) {
            new DemoRunner().runSecurityOnly();
            return;
        }

        if (args.length >= 2 && args[0].equals("attack")) {
            Attack attack = switch (args[1]) {
                case "double-spend" -> new DoubleSpendAttack();
                case "invalid-signature" -> new InvalidSignatureAttack();
                case "cross-shard-replay" -> new CrossShardReplayAttack();
                case "cross-shard-timeout" -> new CrossShardTimeoutAttack();
                default -> null;
            };
            if (attack != null) {
                AttackResult result = attack.run();
                System.out.println(result.render());
                if (!result.defenseWorked()) {
                    System.exit(1);
                }
                return;
            }
        }

        printHelp();
        if (!args[0].equals("help") && !args[0].equals("--help")) {
            System.exit(2);
        }
    }

    private static void printHelp() {
        System.out.println("Uso:");
        System.out.println("  java dltlab.app.DltLabCLI demo full");
        System.out.println("  java dltlab.app.DltLabCLI demo mempool");
        System.out.println("  java dltlab.app.DltLabCLI demo mev");
        System.out.println("  java dltlab.app.DltLabCLI demo defi");
        System.out.println("  java dltlab.app.DltLabCLI demo consensus");
        System.out.println("  java dltlab.app.DltLabCLI demo adversarial");
        System.out.println("  java dltlab.app.DltLabCLI demo sharding");
        System.out.println("  java dltlab.app.DltLabCLI verify");
        System.out.println("  java dltlab.app.DltLabCLI security");
        System.out.println("  java dltlab.app.DltLabCLI attack double-spend");
        System.out.println("  java dltlab.app.DltLabCLI attack invalid-signature");
        System.out.println("  java dltlab.app.DltLabCLI attack cross-shard-replay");
        System.out.println("  java dltlab.app.DltLabCLI attack cross-shard-timeout");
    }
}
