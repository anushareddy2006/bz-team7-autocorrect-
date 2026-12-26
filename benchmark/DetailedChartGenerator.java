import java.awt.*;
import java.awt.image.BufferedImage;
import java.io.*;
import java.nio.charset.StandardCharsets;
import java.nio.file.*;
import java.util.*;
import java.util.List;
import javax.imageio.ImageIO;

/** Generates the four requested charts from benchmark_report.csv. */
public class DetailedChartGenerator {
    static final Color NAVY = new Color(15, 23, 42);
    static final Color MUTED = new Color(100, 116, 139);
    static final Color GRID = new Color(226, 232, 240);
    static final Color BLUE = new Color(37, 99, 235);
    static final Color GREEN = new Color(5, 150, 105);
    static final Color WHITE = Color.WHITE;

    static final class Run {
        int size;
        String approach;
        int repetition;
        int queryCount;
        double totalMs;
        double averageQueryMs;
        long dpCalculations;
        long peakAuxBytes;

        String key() {
            return size + "|" + approach + "|" + repetition;
        }
    }

    static final class Series {
        final String label;
        final Color color;
        final double[] values;

        Series(String label, Color color, double[] values) {
            this.label = label;
            this.color = color;
            this.values = values;
        }
    }

    static List<String> parseCsvLine(String line) {
        List<String> fields = new ArrayList<>();
        StringBuilder field = new StringBuilder();
        boolean quoted = false;
        for (int i = 0; i < line.length(); i++) {
            char c = line.charAt(i);
            if (quoted && c == '"' && i + 1 < line.length() && line.charAt(i + 1) == '"') {
                field.append('"');
                i++;
            } else if (c == '"') {
                quoted = !quoted;
            } else if (c == ',' && !quoted) {
                fields.add(field.toString());
                field.setLength(0);
            } else {
                field.append(c);
            }
        }
        fields.add(field.toString());
        return fields;
    }

    static List<Run> loadRuns(Path path) throws IOException {
        Map<String, Run> runs = new LinkedHashMap<>();
        try (BufferedReader reader = Files.newBufferedReader(path, StandardCharsets.UTF_8)) {
            String header = reader.readLine();
            if (header == null || !header.startsWith("dictionary_size,approach,repetition,")) {
                throw new IllegalStateException("Unexpected benchmark CSV header: " + path);
            }
            String line;
            while ((line = reader.readLine()) != null) {
                List<String> fields = parseCsvLine(line);
                if (fields.size() != 23) {
                    throw new IllegalStateException("Expected 23 CSV columns, got " + fields.size());
                }
                int size = Integer.parseInt(fields.get(0));
                String approach = fields.get(1);
                int repetition = Integer.parseInt(fields.get(2));
                Run run = runs.computeIfAbsent(size + "|" + approach + "|" + repetition, key -> {
                    Run created = new Run();
                    created.size = size;
                    created.approach = approach;
                    created.repetition = repetition;
                    created.totalMs = Double.parseDouble(fields.get(7));
                    created.averageQueryMs = Double.parseDouble(fields.get(8));
                    return created;
                });
                if (Math.abs(run.totalMs - Double.parseDouble(fields.get(7))) > 0.0001) {
                    throw new IllegalStateException("Inconsistent run totals in benchmark CSV.");
                }
                run.queryCount++;
                run.dpCalculations += Long.parseLong(fields.get(9));
                run.peakAuxBytes = Math.max(run.peakAuxBytes, Long.parseLong(fields.get(13)));
            }
        }
        List<Run> result = new ArrayList<>(runs.values());
        if (result.size() != 50) {
            throw new IllegalStateException("Expected 50 approach/repetition records; found " + result.size());
        }
        for (Run run : result) {
            if (run.queryCount != 100) {
                throw new IllegalStateException("Expected 100 timed queries for " + run.key()
                        + "; found " + run.queryCount);
            }
        }
        return result;
    }

    static Run findRun(List<Run> runs, int size, String approach, int repetition) {
        for (Run run : runs) {
            if (run.size == size && run.approach.equals(approach) && run.repetition == repetition) {
                return run;
            }
        }
        throw new IllegalStateException("Missing run for " + size + "/" + approach + "/" + repetition);
    }

    static double average(List<Run> runs, int size, String approach, int metric) {
        double sum = 0;
        for (int repetition = 1; repetition <= 5; repetition++) {
            Run run = findRun(runs, size, approach, repetition);
            sum += metric == 0 ? run.averageQueryMs
                    : metric == 1 ? run.dpCalculations
                    : run.peakAuxBytes;
        }
        return sum / 5.0;
    }

    static void renderLineChart(Path output, String title, String subtitle, String yLabel,
                                String[] categories, List<Series> series, boolean groupBySize)
            throws IOException {
        int width = 1500;
        int height = groupBySize ? 780 : 850;
        int left = 120;
        int right = 70;
        int top = 120;
        int bottom = groupBySize ? 145 : 150;
        int plotWidth = width - left - right;
        int plotHeight = height - top - bottom;
        double maxValue = 0;
        for (Series item : series) {
            for (double value : item.values) maxValue = Math.max(maxValue, value);
        }
        maxValue = maxValue <= 0 ? 1 : maxValue * 1.12;

        BufferedImage image = new BufferedImage(width, height, BufferedImage.TYPE_INT_RGB);
        Graphics2D g = image.createGraphics();
        g.setRenderingHint(RenderingHints.KEY_ANTIALIASING, RenderingHints.VALUE_ANTIALIAS_ON);
        g.setRenderingHint(RenderingHints.KEY_TEXT_ANTIALIASING, RenderingHints.VALUE_TEXT_ANTIALIAS_ON);
        g.setColor(new Color(248, 250, 252));
        g.fillRect(0, 0, width, height);
        g.setColor(NAVY);
        g.setFont(new Font("SansSerif", Font.BOLD, 28));
        g.drawString(title, left, 46);
        g.setColor(MUTED);
        g.setFont(new Font("SansSerif", Font.PLAIN, 15));
        g.drawString(subtitle, left, 76);

        for (int tick = 0; tick <= 5; tick++) {
            int y = top + plotHeight - (int) (tick / 5.0 * plotHeight);
            double value = tick / 5.0 * maxValue;
            g.setColor(GRID);
            g.drawLine(left, y, left + plotWidth, y);
            g.setColor(MUTED);
            g.setFont(new Font("SansSerif", Font.PLAIN, 12));
            String label = String.format(Locale.US, "%,.0f", value);
            g.drawString(label, left - g.getFontMetrics().stringWidth(label) - 12, y + 4);
        }
        g.setColor(NAVY);
        g.setFont(new Font("SansSerif", Font.BOLD, 13));
        g.drawString(yLabel, 20, top - 18);

        int count = categories.length;
        int[] xs = new int[count];
        for (int i = 0; i < count; i++) {
            xs[i] = left + (count == 1 ? plotWidth / 2 : (int) (i * plotWidth / (double) (count - 1)));
        }
        if (groupBySize) {
            for (int group = 1; group < 5; group++) {
                int x = (xs[group * 5 - 1] + xs[group * 5]) / 2;
                g.setColor(new Color(203, 213, 225));
                g.setStroke(new BasicStroke(1f, BasicStroke.CAP_BUTT, BasicStroke.JOIN_BEVEL,
                        0, new float[]{4}, 0));
                g.drawLine(x, top, x, top + plotHeight);
            }
        }

        for (Series item : series) {
            g.setColor(item.color);
            g.setStroke(new BasicStroke(3f, BasicStroke.CAP_ROUND, BasicStroke.JOIN_ROUND));
            for (int i = 0; i < item.values.length - 1; i++) {
                int y1 = top + plotHeight - (int) (item.values[i] / maxValue * plotHeight);
                int y2 = top + plotHeight - (int) (item.values[i + 1] / maxValue * plotHeight);
                g.drawLine(xs[i], y1, xs[i + 1], y2);
            }
            for (int i = 0; i < item.values.length; i++) {
                int y = top + plotHeight - (int) (item.values[i] / maxValue * plotHeight);
                g.fillOval(xs[i] - 5, y - 5, 10, 10);
            }
        }

        g.setColor(NAVY);
        g.setStroke(new BasicStroke(1.5f));
        g.drawLine(left, top + plotHeight, left + plotWidth, top + plotHeight);
        g.drawLine(left, top, left, top + plotHeight);
        g.setFont(new Font("SansSerif", Font.PLAIN, groupBySize ? 10 : 12));
        for (int i = 0; i < count; i++) {
            String label = categories[i];
            int textWidth = g.getFontMetrics().stringWidth(label);
            g.setColor(MUTED);
            g.drawString(label, xs[i] - textWidth / 2, top + plotHeight + 20);
        }
        g.setColor(NAVY);
        g.setFont(new Font("SansSerif", Font.BOLD, 13));
        String xLabel = groupBySize ? "Dictionary size / repetition" : "Dictionary size (words)";
        g.drawString(xLabel, left + plotWidth / 2 - g.getFontMetrics().stringWidth(xLabel) / 2,
                height - 34);

        int legendX = left;
        int legendY = height - 70;
        g.setFont(new Font("SansSerif", Font.BOLD, 13));
        for (Series item : series) {
            g.setColor(item.color);
            g.fillRoundRect(legendX, legendY, 24, 5, 4, 4);
            g.setColor(NAVY);
            g.drawString(item.label, legendX + 32, legendY + 6);
            legendX += 260;
        }
        g.dispose();
        ImageIO.write(image, "png", output.toFile());
    }

    public static void main(String[] args) throws Exception {
        Path root = Paths.get("").toAbsolutePath();
        Path csvPath = root.resolve("benchmark/benchmark_report.csv");
        Path outputDir = root.resolve("benchmark/graphs");
        List<Run> runs = loadRuns(csvPath);
        Files.createDirectories(outputDir);

        int[] sizes = {1000, 10000, 50000, 100000, 500000};
        String[] sizeLabels = {"1,000", "10,000", "50,000", "100,000", "500,000"};
        double[] naiveTime = new double[sizes.length];
        double[] optimizedTime = new double[sizes.length];
        double[] naiveDp = new double[sizes.length];
        double[] optimizedDp = new double[sizes.length];
        double[] naiveMemory = new double[sizes.length];
        double[] optimizedMemory = new double[sizes.length];
        for (int i = 0; i < sizes.length; i++) {
            naiveTime[i] = average(runs, sizes[i], "naive", 0);
            optimizedTime[i] = average(runs, sizes[i], "optimized", 0);
            naiveDp[i] = average(runs, sizes[i], "naive", 1);
            optimizedDp[i] = average(runs, sizes[i], "optimized", 1);
            naiveMemory[i] = average(runs, sizes[i], "naive", 2);
            optimizedMemory[i] = average(runs, sizes[i], "optimized", 2);
        }

        renderLineChart(outputDir.resolve("dictionary_size_execution_time.png"),
                "Dictionary Size vs Execution Time",
                "Mean execution time per query across five measured repetitions (milliseconds)",
                "Average query latency (ms)", sizeLabels,
                Arrays.asList(new Series("Naive - 100-query run", new Color(220, 38, 38), naiveTime),
                        new Series("Optimized - 100-query run", GREEN, optimizedTime)), false);
        renderLineChart(outputDir.resolve("dictionary_size_dp_calculations.png"),
                "Dictionary Size vs DP Calculations",
                "Mean number of candidate distance evaluations per 100-query batch",
                "Distance evaluations", sizeLabels,
                Arrays.asList(new Series("Naive", new Color(220, 38, 38), naiveDp),
                        new Series("Optimized", GREEN, optimizedDp)), false);
        renderLineChart(outputDir.resolve("dictionary_size_aux_memory.png"),
                "Dictionary Size vs Auxiliary Memory",
                "Mean per-query peak estimated DP workspace across five repetitions (bytes)",
                "Estimated DP workspace (bytes)", sizeLabels,
                Arrays.asList(new Series("Naive full matrix", new Color(220, 38, 38), naiveMemory),
                        new Series("Optimized rolling rows", GREEN, optimizedMemory)), false);

        String[] runLabels = new String[25];
        double[] naiveRepeats = new double[25];
        double[] optimizedRepeats = new double[25];
        int index = 0;
        for (int sizeIndex = 0; sizeIndex < sizes.length; sizeIndex++) {
            for (int repetition = 1; repetition <= 5; repetition++) {
                Run naive = findRun(runs, sizes[sizeIndex], "naive", repetition);
                Run optimized = findRun(runs, sizes[sizeIndex], "optimized", repetition);
                runLabels[index] = (sizes[sizeIndex] / 1000) + "k/R" + repetition;
                naiveRepeats[index] = naive.totalMs;
                optimizedRepeats[index] = optimized.totalMs;
                index++;
            }
        }
        renderLineChart(outputDir.resolve("execution_time_five_repetitions.png"),
                "Execution Time Across Five Repetitions",
                "Each point is the total measured time for that 100-query run (milliseconds)",
                "Time (ms)", runLabels,
                Arrays.asList(new Series("Naive", new Color(220, 38, 38), naiveRepeats),
                        new Series("Optimized", GREEN, optimizedRepeats)), true);

        System.out.println("Generated four measured benchmark graphs in " + outputDir);
    }
}
