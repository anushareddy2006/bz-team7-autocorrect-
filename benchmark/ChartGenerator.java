import java.awt.*;
import java.awt.geom.*;
import java.awt.image.BufferedImage;
import java.io.*;
import java.nio.charset.StandardCharsets;
import java.nio.file.*;
import java.util.*;
import java.util.List;
import java.util.regex.*;
import javax.imageio.ImageIO;

/**
 * Generates publication-quality PNG charts, architecture diagram, and the
 * 1-slide maximum expo presentation deck directly from benchmark/results_java.json.
 * Zero external dependencies — uses JDK 17 Graphics2D in headless mode.
 */
public class ChartGenerator {

    static class Row {
        int size;
        double naiveMs, optMs, speedup, latRedPct;
        long naiveCalcs, optCalcs, eliminated;
        double elimPct, dpCellsSavedPct;
        double naivePeakBytes, optPeakBytes, auxSavedPct;
        double precisionAt5, noMatchAcc;
        double naiveAllocMb, optAllocMb;
    }

    static final Color NAVY = new Color(15, 23, 42);
    static final Color SLATE = new Color(51, 65, 85);
    static final Color MUTED = new Color(100, 116, 139);
    static final Color GRID = new Color(226, 232, 240);
    static final Color BG = new Color(248, 250, 252);
    static final Color RED = new Color(220, 38, 38);
    static final Color GREEN = new Color(5, 150, 105);
    static final Color BLUE = new Color(37, 99, 235);
    static final Color AMBER = new Color(245, 158, 11);
    static final Color WHITE = Color.WHITE;

    static List<Row> parseResults(String json) {
        List<Row> list = new ArrayList<>();
        Pattern blockPat = Pattern.compile("\\{[^{}]*\"dictionary_size\"[^{}]*\\}", Pattern.DOTALL);
        Matcher bm = blockPat.matcher(json);
        while (bm.find()) {
            String b = bm.group();
            Row r = new Row();
            r.size = (int) getNum(b, "dictionary_size");
            r.naiveMs = getNum(b, "naive_avg_latency_ms");
            r.optMs = getNum(b, "optimized_avg_latency_ms");
            r.speedup = getNum(b, "speedup_x");
            r.latRedPct = getNum(b, "latency_reduction_pct");
            r.naiveCalcs = (long) getNum(b, "naive_total_dp_calculations");
            r.optCalcs = (long) getNum(b, "optimized_total_dp_calculations");
            r.eliminated = (long) getNum(b, "candidates_eliminated");
            r.elimPct = getNum(b, "elimination_pct");
            r.dpCellsSavedPct = getNum(b, "dp_cells_saved_pct");
            r.naivePeakBytes = getNum(b, "naive_peak_aux_bytes_single");
            r.optPeakBytes = getNum(b, "optimized_peak_aux_bytes_single");
            r.auxSavedPct = getNum(b, "peak_aux_saved_pct");
            r.naiveAllocMb = getNum(b, "naive_peak_aux_mb_single") * 1024.0;
            r.optAllocMb = getNum(b, "optimized_peak_aux_mb_single") * 1024.0;
            r.precisionAt5 = getNum(b, "precision_at_5_pct");
            r.noMatchAcc = getNum(b, "no_match_accuracy_pct");
            list.add(r);
        }
        return list;
    }

    static double getNum(String block, String key) {
        Matcher m = Pattern.compile("\"" + key + "\"\\s*:\\s*([0-9.eE+-]+)").matcher(block);
        return m.find() ? Double.parseDouble(m.group(1)) : 0.0;
    }

    static void setupAA(Graphics2D g) {
        g.setRenderingHint(RenderingHints.KEY_ANTIALIASING, RenderingHints.VALUE_ANTIALIAS_ON);
        g.setRenderingHint(RenderingHints.KEY_TEXT_ANTIALIASING, RenderingHints.VALUE_TEXT_ANTIALIAS_ON);
        g.setRenderingHint(RenderingHints.KEY_RENDERING, RenderingHints.VALUE_RENDER_QUALITY);
    }

    static String sizeLabel(int v) {
        if (v >= 1000000) return (v / 1000000) + "M";
        if (v >= 1000) return (v / 1000) + "k";
        return String.valueOf(v);
    }

    static void drawCard(Graphics2D g, int x, int y, int w, int h, Color fill, Color stroke) {
        g.setColor(fill);
        g.fillRoundRect(x, y, w, h, 18, 18);
        if (stroke != null) {
            g.setColor(stroke);
            g.setStroke(new BasicStroke(1.5f));
            g.drawRoundRect(x, y, w, h, 18, 18);
        }
    }

    static void drawDualLineChart(
            Graphics2D g, int x, int y, int w, int h,
            String title, String subtitle, String yUnit,
            List<Row> rows, double[] naiveVals, double[] optVals,
            String[] badges, boolean showMillions
    ) {
        drawCard(g, x, y, w, h, WHITE, GRID);
        g.setColor(NAVY);
        g.setFont(new Font("SansSerif", Font.BOLD, 20));
        g.drawString(title, x + 28, y + 36);
        g.setColor(MUTED);
        g.setFont(new Font("SansSerif", Font.PLAIN, 13));
        g.drawString(subtitle, x + 28, y + 58);

        // Legend
        int lx = x + w - 265;
        g.setColor(RED);
        g.fillRoundRect(lx, y + 26, 18, 5, 4, 4);
        g.setColor(SLATE);
        g.setFont(new Font("SansSerif", Font.BOLD, 12));
        g.drawString("Naive (Full Matrix)", lx + 24, y + 33);

        g.setColor(GREEN);
        g.fillRoundRect(lx, y + 46, 18, 5, 4, 4);
        g.setColor(SLATE);
        g.drawString("Optimized (Filter + Rolling)", lx + 24, y + 53);

        int px = x + 78, py = y + 84, pw = w - 110, ph = h - 140;
        double maxVal = 0;
        for (double v : naiveVals) maxVal = Math.max(maxVal, v);
        for (double v : optVals) maxVal = Math.max(maxVal, v);
        maxVal = maxVal == 0 ? 1 : maxVal * 1.26;

        // Grid lines
        int ticks = 5;
        g.setFont(new Font("SansSerif", Font.PLAIN, 12));
        for (int t = 0; t <= ticks; t++) {
            int gy = py + ph - (int) ((t / (double) ticks) * ph);
            g.setColor(GRID);
            g.setStroke(new BasicStroke(1f));
            g.drawLine(px, gy, px + pw, gy);
            double val = (t / (double) ticks) * maxVal;
            String lbl = showMillions ? String.format("%.1fM", val / 1e6) : String.format("%.0f", val);
            if (!showMillions && maxVal < 15) lbl = String.format("%.1f", val);
            FontMetrics fm = g.getFontMetrics();
            g.setColor(MUTED);
            g.drawString(lbl, px - fm.stringWidth(lbl) - 10, gy + 4);
        }

        // Y-axis unit
        g.setColor(MUTED);
        g.setFont(new Font("SansSerif", Font.BOLD, 11));
        g.drawString(yUnit, x + 16, py - 10);

        int n = rows.size();
        int[] xs = new int[n];
        int[] ny = new int[n];
        int[] oy = new int[n];
        for (int i = 0; i < n; i++) {
            xs[i] = px + (n == 1 ? pw / 2 : (int) ((i / (double) (n - 1)) * (pw - 40)) + 20);
            ny[i] = py + ph - (int) ((naiveVals[i] / maxVal) * ph);
            oy[i] = py + ph - (int) ((optVals[i] / maxVal) * ph);
        }

        // Lines
        g.setStroke(new BasicStroke(3.2f, BasicStroke.CAP_ROUND, BasicStroke.JOIN_ROUND));
        g.setColor(RED);
        for (int i = 0; i < n - 1; i++) g.drawLine(xs[i], ny[i], xs[i + 1], ny[i + 1]);
        g.setColor(GREEN);
        for (int i = 0; i < n - 1; i++) g.drawLine(xs[i], oy[i], xs[i + 1], oy[i + 1]);

        // Points + Labels + X-axis
        for (int i = 0; i < n; i++) {
            g.setColor(RED);
            g.fillOval(xs[i] - 5, ny[i] - 5, 10, 10);
            g.setColor(WHITE);
            g.fillOval(xs[i] - 2, ny[i] - 2, 4, 4);

            g.setColor(GREEN);
            g.fillOval(xs[i] - 5, oy[i] - 5, 10, 10);
            g.setColor(WHITE);
            g.fillOval(xs[i] - 2, oy[i] - 2, 4, 4);

            // Value labels for key points (never overlap x-axis or badge pill)
            g.setFont(new Font("SansSerif", Font.BOLD, 11));
            String nTxt = showMillions ? String.format("%.1fM", naiveVals[i] / 1e6) : String.format("%.1f", naiveVals[i]);
            String oTxt = showMillions ? String.format("%.1fM", optVals[i] / 1e6) : String.format("%.1f", optVals[i]);
            g.setColor(RED);
            FontMetrics fm = g.getFontMetrics();
            g.drawString(nTxt, xs[i] - fm.stringWidth(nTxt) / 2, ny[i] - 11);
            g.setColor(GREEN);
            int oYPos = oy[i] + 19;
            if (oYPos > py + ph - 6) {
                oYPos = oy[i] - 10;
                if (ny[i] > oYPos - 14 && ny[i] < oYPos + 14) {
                    oYPos = Math.min(py + ph - 6, ny[i] - 26);
                }
            }
            if (i >= 2) {
                g.drawString(oTxt, xs[i] - fm.stringWidth(oTxt) / 2, oYPos);
            } else {
                // For 1k / 10k where naive & opt sit near y=0, show opt neatly offset right-above or omit overlap
                g.drawString(oTxt, xs[i] + 10, oy[i] - 2);
            }

            // Speedup/saving pill cleanly above the red value label
            if (badges != null && i >= n - 2) {
                String b = badges[i];
                int bw = fm.stringWidth(b) + 12;
                int bx = Math.min(x + w - bw - 14, Math.max(px, xs[i] - bw / 2));
                int by = Math.max(py + 2, ny[i] - 46);
                g.setColor(new Color(236, 253, 245));
                g.fillRoundRect(bx, by, bw, 19, 8, 8);
                g.setColor(GREEN);
                g.drawRoundRect(bx, by, bw, 19, 8, 8);
                g.drawString(b, bx + 6, by + 13);
            }

            // X label
            String xl = sizeLabel(rows.get(i).size);
            g.setColor(NAVY);
            g.setFont(new Font("SansSerif", Font.BOLD, 12));
            g.drawString(xl, xs[i] - g.getFontMetrics().stringWidth(xl) / 2, py + ph + 24);
        }

        // X axis line & caption
        g.setColor(NAVY);
        g.setStroke(new BasicStroke(1.5f));
        g.drawLine(px, py + ph, px + pw, py + ph);
        g.drawLine(px, py, px, py + ph);
        g.setColor(MUTED);
        g.setFont(new Font("SansSerif", Font.BOLD, 12));
        String xCap = "Dictionary Size (V words) — 100 queries × 5 repeats";
        g.drawString(xCap, px + (pw - g.getFontMetrics().stringWidth(xCap)) / 2, py + ph + 46);
    }

    static void drawBarComparison(
            Graphics2D g, int x, int y, int w, int h,
            String title, String subtitle,
            List<Row> rows
    ) {
        drawCard(g, x, y, w, h, WHITE, GRID);
        g.setColor(NAVY);
        g.setFont(new Font("SansSerif", Font.BOLD, 20));
        g.drawString(title, x + 28, y + 36);
        g.setColor(MUTED);
        g.setFont(new Font("SansSerif", Font.PLAIN, 13));
        g.drawString(subtitle, x + 28, y + 58);

        int px = x + 78, py = y + 84, pw = w - 110, ph = h - 140;
        double maxVal = 0;
        for (Row r : rows) maxVal = Math.max(maxVal, r.naiveAllocMb);
        maxVal = Math.max(1, maxVal * 1.18);

        for (int t = 0; t <= 5; t++) {
            int gy = py + ph - (int) ((t / 5.0) * ph);
            g.setColor(GRID);
            g.drawLine(px, gy, px + pw, gy);
            String lbl = String.format("%.0f", (t / 5.0) * maxVal);
            g.setColor(MUTED);
            g.setFont(new Font("SansSerif", Font.PLAIN, 12));
            g.drawString(lbl, px - g.getFontMetrics().stringWidth(lbl) - 10, gy + 4);
        }
        g.setColor(MUTED);
        g.setFont(new Font("SansSerif", Font.BOLD, 11));
        g.drawString("KB / query", x + 14, py - 10);

        int n = rows.size();
        int groupW = pw / n;
        int barW = Math.min(34, groupW / 3);
        for (int i = 0; i < n; i++) {
            Row r = rows.get(i);
            int cx = px + i * groupW + groupW / 2;
            int nh = (int) ((r.naiveAllocMb / maxVal) * ph);
            int oh = (int) ((r.optAllocMb / maxVal) * ph);
            g.setColor(RED);
            g.fillRoundRect(cx - barW - 3, py + ph - nh, barW, nh, 6, 6);
            g.setColor(GREEN);
            g.fillRoundRect(cx + 3, py + ph - oh, barW, Math.max(3, oh), 6, 6);

            g.setFont(new Font("SansSerif", Font.BOLD, 11));
            g.setColor(RED);
            String ns = String.format("%.1f", r.naiveAllocMb);
            g.drawString(ns, cx - barW / 2 - 3 - g.getFontMetrics().stringWidth(ns) / 2, py + ph - nh - 6);
            g.setColor(GREEN);
            String os = String.format("%.1f", r.optAllocMb);
            g.drawString(os, cx + barW / 2 + 3 - g.getFontMetrics().stringWidth(os) / 2, py + ph - Math.max(3, oh) - 6);

            String xl = sizeLabel(r.size);
            g.setColor(NAVY);
            g.setFont(new Font("SansSerif", Font.BOLD, 12));
            g.drawString(xl, cx - g.getFontMetrics().stringWidth(xl) / 2, py + ph + 24);
        }
        g.setColor(NAVY);
        g.setStroke(new BasicStroke(1.5f));
        g.drawLine(px, py + ph, px + pw, py + ph);
        g.drawLine(px, py, px, py + ph);

        g.setColor(MUTED);
        g.setFont(new Font("SansSerif", Font.BOLD, 12));
        String cap = "Dictionary Size (V) — Peak DP Auxiliary Workspace per Query (KB)";
        g.drawString(cap, px + (pw - g.getFontMetrics().stringWidth(cap)) / 2, py + ph + 46);
    }

    static void drawEliminationChart(Graphics2D g, int x, int y, int w, int h, List<Row> rows) {
        drawCard(g, x, y, w, h, WHITE, GRID);
        g.setColor(NAVY);
        g.setFont(new Font("SansSerif", Font.BOLD, 20));
        g.drawString("Candidates Eliminated & Precision@5", x + 28, y + 36);
        g.setColor(MUTED);
        g.setFont(new Font("SansSerif", Font.PLAIN, 13));
        g.drawString("Length filter pruning % (blue) vs Top-5 accuracy (emerald) • 100% max", x + 28, y + 58);

        int px = x + 78, py = y + 84, pw = w - 110, ph = h - 140;
        for (int t = 0; t <= 5; t++) {
            int gy = py + ph - (int) ((t / 5.0) * ph);
            g.setColor(GRID);
            g.drawLine(px, gy, px + pw, gy);
            String lbl = (t * 20) + "%";
            g.setColor(MUTED);
            g.setFont(new Font("SansSerif", Font.PLAIN, 12));
            g.drawString(lbl, px - g.getFontMetrics().stringWidth(lbl) - 10, gy + 4);
        }

        int n = rows.size();
        int groupW = pw / n;
        int barW = Math.min(34, groupW / 3);
        for (int i = 0; i < n; i++) {
            Row r = rows.get(i);
            int cx = px + i * groupW + groupW / 2;
            int eh = (int) ((r.elimPct / 100.0) * ph);
            int phBar = (int) ((r.precisionAt5 / 100.0) * ph);
            g.setColor(BLUE);
            g.fillRoundRect(cx - barW - 3, py + ph - eh, barW, eh, 6, 6);
            g.setColor(GREEN);
            g.fillRoundRect(cx + 3, py + ph - phBar, barW, phBar, 6, 6);

            g.setFont(new Font("SansSerif", Font.BOLD, 10));
            g.setColor(BLUE);
            String es = String.format("%.1f%%", r.elimPct);
            g.drawString(es, cx - barW / 2 - 3 - g.getFontMetrics().stringWidth(es) / 2, py + ph - eh - 5);
            g.setColor(GREEN);
            String ps = String.format("%.0f%%", r.precisionAt5);
            g.drawString(ps, cx + barW / 2 + 3 - g.getFontMetrics().stringWidth(ps) / 2, py + ph - phBar - 5);

            String xl = sizeLabel(r.size);
            g.setColor(NAVY);
            g.setFont(new Font("SansSerif", Font.BOLD, 12));
            g.drawString(xl, cx - g.getFontMetrics().stringWidth(xl) / 2, py + ph + 24);
        }
        g.setColor(NAVY);
        g.setStroke(new BasicStroke(1.5f));
        g.drawLine(px, py + ph, px + pw, py + ph);
        g.drawLine(px, py, px, py + ph);
        g.setColor(MUTED);
        g.setFont(new Font("SansSerif", Font.BOLD, 12));
        String cap = "Dictionary Size (V) — Pruning Rate & Retrieval Quality (T = 2)";
        g.drawString(cap, px + (pw - g.getFontMetrics().stringWidth(cap)) / 2, py + ph + 46);
    }

    static void renderBenchmarkChart(List<Row> rows, Path out) throws IOException {
        int W = 1600, H = 640;
        BufferedImage img = new BufferedImage(W, H, BufferedImage.TYPE_INT_RGB);
        Graphics2D g = img.createGraphics();
        setupAA(g);
        g.setColor(BG);
        g.fillRect(0, 0, W, H);

        // Title bar
        g.setColor(NAVY);
        g.fillRect(0, 0, W, 86);
        g.setColor(AMBER);
        g.fillRect(0, 82, W, 4);
        g.setColor(WHITE);
        g.setFont(new Font("SansSerif", Font.BOLD, 28));
        g.drawString("AutoCorrect Benchmark — Naive vs Optimized (1,000 to 500,000 Words)", 42, 42);
        g.setColor(new Color(148, 163, 184));
        g.setFont(new Font("SansSerif", Font.PLAIN, 15));
        g.drawString("Team 7 | E-commerce Product Search (Amazon / Flipkart) | 100 mixed queries × 5 repeats | Single-threaded JDK 17 (shared dataset)", 42, 68);

        double[] nMs = rows.stream().mapToDouble(r -> r.naiveMs).toArray();
        double[] oMs = rows.stream().mapToDouble(r -> r.optMs).toArray();
        String[] sBadges = rows.stream().map(r -> String.format("%.2fx faster", r.speedup)).toArray(String[]::new);

        double[] nCalc = rows.stream().mapToDouble(r -> r.naiveCalcs).toArray();
        double[] oCalc = rows.stream().mapToDouble(r -> r.optCalcs).toArray();
        String[] eBadges = rows.stream().map(r -> String.format("-%.1f%% DP calls", r.elimPct)).toArray(String[]::new);

        drawDualLineChart(g, 32, 112, 756, 496,
                "Average Query Latency (ms)",
                "Lower is better — measured end-to-end per query (T = 2)",
                "ms / query", rows, nMs, oMs, sBadges, false);

        drawDualLineChart(g, 812, 112, 756, 496,
                "Total DP Calculations (100 Queries)",
                "Number of dictionary words requiring Levenshtein DP",
                "DP calls", rows, nCalc, oCalc, eBadges, true);

        g.dispose();
        ImageIO.write(img, "png", out.toFile());
    }

    static void renderMemoryPrecisionChart(List<Row> rows, Path out) throws IOException {
        int W = 1600, H = 640;
        BufferedImage img = new BufferedImage(W, H, BufferedImage.TYPE_INT_RGB);
        Graphics2D g = img.createGraphics();
        setupAA(g);
        g.setColor(BG);
        g.fillRect(0, 0, W, H);

        g.setColor(NAVY);
        g.fillRect(0, 0, W, 86);
        g.setColor(GREEN);
        g.fillRect(0, 82, W, 4);
        g.setColor(WHITE);
        g.setFont(new Font("SansSerif", Font.BOLD, 28));
        g.drawString("Memory Efficiency & Retrieval Quality — Length Filter + Rolling Rows", 42, 42);
        g.setColor(new Color(148, 163, 184));
        g.setFont(new Font("SansSerif", Font.PLAIN, 15));
        g.drawString("O(M × L) full 2D matrix vs O(min(M, L)) rolling rows • Identical top-5 outputs verified at every dictionary size", 42, 68);

        drawBarComparison(g, 32, 112, 756, 496,
                "Peak DP Auxiliary Workspace per Query",
                "Red: Estimated naive matrix workspace • Green: estimated rolling-row workspace",
                rows);

        drawEliminationChart(g, 812, 112, 756, 496, rows);

        g.dispose();
        ImageIO.write(img, "png", out.toFile());
    }

    static void renderArchitectureDiagram(Path out) throws IOException {
        int W = 1600, H = 620;
        BufferedImage img = new BufferedImage(W, H, BufferedImage.TYPE_INT_RGB);
        Graphics2D g = img.createGraphics();
        setupAA(g);
        g.setColor(BG);
        g.fillRect(0, 0, W, H);

        g.setColor(NAVY);
        g.fillRect(0, 0, W, 82);
        g.setColor(BLUE);
        g.fillRect(0, 78, W, 4);
        g.setColor(WHITE);
        g.setFont(new Font("SansSerif", Font.BOLD, 28));
        g.drawString("ShopSmart AutoCorrect — System Architecture", 42, 44);
        g.setColor(new Color(148, 163, 184));
        g.setFont(new Font("SansSerif", Font.PLAIN, 15));
        g.drawString("Team 7 | Faithful Edit-Distance Pipeline (No Silent Auto-Correction)", 42, 67);

        String[][] boxes = {
            {"1. User Query", "Misspelled input\n\"wireles headfones\"\nThreshold T = 2", "#0f172a"},
            {"2. REST API", "Python HTTP Server\n/api/search\n/api/compare  /api/trace", "#1e3a8a"},
            {"3. Length Filter", "|len(w) - len(q)| ≤ T\nO(1) check per word\n~60-70% eliminated", "#b45309"},
            {"4. Rolling-Row DP", "Levenshtein distance\n2 rows only (swapped)\nO(min(M, L)) aux space", "#047857"},
            {"5. Ranker", "Sort by:\n1) editDistance ASC\n2) frequency DESC", "#6d28d9"},
            {"6. UI Response", "\"Did you mean?\" banner\nNO silent rewrite\nExact catalog retrieval", "#0f766e"},
        };

        int bx = 38, by = 180, bw = 222, bh = 215, gap = 36;
        for (int i = 0; i < boxes.length; i++) {
            int cx = bx + i * (bw + gap);
            Color hdr = Color.decode(boxes[i][2]);
            drawCard(g, cx, by, bw, bh, WHITE, hdr);
            g.setColor(hdr);
            g.fillRoundRect(cx, by, bw, 46, 16, 16);
            g.fillRect(cx, by + 28, bw, 18);
            g.setColor(WHITE);
            g.setFont(new Font("SansSerif", Font.BOLD, 17));
            g.drawString(boxes[i][0], cx + 16, by + 30);

            g.setColor(SLATE);
            g.setFont(new Font("SansSerif", Font.PLAIN, 15));
            String[] lines = boxes[i][1].split("\n");
            int ly = by + 92;
            for (String line : lines) {
                g.drawString(line, cx + 16, ly);
                ly += 34;
            }

            if (i < boxes.length - 1) {
                int ax1 = cx + bw + 4, ax2 = cx + bw + gap - 4, ay = by + bh / 2;
                g.setColor(NAVY);
                g.setStroke(new BasicStroke(3f));
                g.drawLine(ax1, ay, ax2, ay);
                Polygon arrow = new Polygon(
                        new int[]{ax2, ax2 - 10, ax2 - 10},
                        new int[]{ay, ay - 7, ay + 7}, 3);
                g.fill(arrow);
            }
        }

        // Bottom data layer boxes
        drawCard(g, 296, 448, 440, 118, new Color(239, 246, 255), BLUE);
        g.setColor(NAVY);
        g.setFont(new Font("SansSerif", Font.BOLD, 17));
        g.drawString("Data Layer (Zero-DB JSON)", 320, 480);
        g.setColor(SLATE);
        g.setFont(new Font("SansSerif", Font.PLAIN, 14));
        g.drawString("• catalog.json — 60 Amazon/Flipkart-style products", 320, 508);
        g.drawString("• dictionary.json — 10,000 weighted search terms", 320, 532);
        g.drawString("• dict_500k.tsv — 500,000 benchmark vocabulary", 320, 554);

        drawCard(g, 796, 448, 760, 118, new Color(236, 253, 245), GREEN);
        g.setColor(NAVY);
        g.setFont(new Font("SansSerif", Font.BOLD, 17));
        g.drawString("Verification & Benchmark Layer", 820, 480);
        g.setColor(SLATE);
        g.setFont(new Font("SansSerif", Font.PLAIN, 14));
        g.drawString("• algorithm/test_autocorrect.py — 8/8 unit tests + exact Naive/Opt equivalence", 820, 508);
        g.drawString("• benchmark/BenchmarkRunner.java — 1k / 10k / 50k / 100k / 500k × 100q × 5 repeats", 820, 532);
        g.drawString("• benchmark/benchmark.py — Matching Python API timings + tracemalloc memory", 820, 554);

        // Connector lines up to pipeline
        g.setColor(BLUE);
        g.setStroke(new BasicStroke(2f, BasicStroke.CAP_BUTT, BasicStroke.JOIN_BEVEL, 0, new float[]{6}, 0));
        g.drawLine(407, 448, 407, 395);
        g.setColor(GREEN);
        g.drawLine(922, 448, 922, 395);

        g.dispose();
        ImageIO.write(img, "png", out.toFile());
    }

    static void renderOneSlide(List<Row> rows, Path out) throws IOException {
        int W = 1920, H = 1080;
        BufferedImage img = new BufferedImage(W, H, BufferedImage.TYPE_INT_RGB);
        Graphics2D g = img.createGraphics();
        setupAA(g);
        g.setColor(BG);
        g.fillRect(0, 0, W, H);

        // Header
        g.setColor(NAVY);
        g.fillRect(0, 0, W, 134);
        g.setColor(AMBER);
        g.fillRect(0, 128, W, 6);
        g.setColor(AMBER);
        g.setFont(new Font("SansSerif", Font.BOLD, 16));
        g.drawString("TEAM 7  •  BZ PROJECT EXPO  •  ONE-SLIDE SUMMARY", 56, 38);
        g.setColor(WHITE);
        g.setFont(new Font("SansSerif", Font.BOLD, 38));
        g.drawString("ShopSmart AutoCorrect: Fast E-Commerce Spelling Correction", 56, 84);
        g.setColor(new Color(203, 213, 225));
        g.setFont(new Font("SansSerif", Font.PLAIN, 18));
        g.drawString("Yashwanthi Nagapuri (25315A6709)   •   Kadipikonda Anusha (24311A05GV)   •   N Nikhil (24311A05EA)", 56, 114);

        Row last = rows.get(rows.size() - 1);

        // Top KPI cards
        String[][] kpis = {
            {"SPEEDUP @ 500K", String.format("%.2fx", last.speedup), String.format("%.1f ms → %.1f ms/query", last.naiveMs, last.optMs), "#d97706"},
            {"LATENCY REDUCED", String.format("%.1f%%", last.latRedPct), "100 queries × 5 repeats (T = 2)", "#059669"},
            {"DP CALLS ELIMINATED", String.format("%.1f%%", last.elimPct), String.format("%,d skipped / query batch", last.eliminated), "#2563eb"},
            {"PRECISION@5 & SAFETY", String.format("%.0f%%", last.precisionAt5), String.format("%.0f%% uncorrectable rejected", last.noMatchAcc), "#0f766e"},
        };
        int kx = 56, kw = 436, kgap = 22;
        for (int i = 0; i < 4; i++) {
            int cx = kx + i * (kw + kgap);
            Color c = Color.decode(kpis[i][3]);
            drawCard(g, cx, 162, kw, 134, WHITE, GRID);
            g.setColor(c);
            g.fillRoundRect(cx, 162, 10, 134, 8, 8);
            g.setColor(MUTED);
            g.setFont(new Font("SansSerif", Font.BOLD, 14));
            g.drawString(kpis[i][0], cx + 28, 196);
            g.setColor(NAVY);
            g.setFont(new Font("SansSerif", Font.BOLD, 46));
            g.drawString(kpis[i][1], cx + 28, 250);
            g.setColor(c);
            g.setFont(new Font("SansSerif", Font.BOLD, 15));
            g.drawString(kpis[i][2], cx + 28, 279);
        }

        // Left: Latency chart
        double[] nMs = rows.stream().mapToDouble(r -> r.naiveMs).toArray();
        double[] oMs = rows.stream().mapToDouble(r -> r.optMs).toArray();
        String[] sBadges = rows.stream().map(r -> String.format("%.2fx faster", r.speedup)).toArray(String[]::new);
        drawDualLineChart(g, 56, 326, 940, 560,
                "Query Latency: Naive vs Optimized (1k–500k Words)",
                "Same dictionary & 100 mixed queries × 5 repeats • Single-threaded JDK 17",
                "ms / query", rows, nMs, oMs, sBadges, false);

        // Right: STAR + Complexity + Edge Case
        drawCard(g, 1026, 326, 838, 290, WHITE, GRID);
        g.setColor(NAVY);
        g.setFont(new Font("SansSerif", Font.BOLD, 22));
        g.drawString("60-Second STAR Pitch Snapshot", 1056, 366);
        String[][] star = {
            {"S — Situation", "Amazon / Flipkart shoppers mistype brands & products (\"amazom\", \"smartphome\")."},
            {"T — Task", "Suggest closest corrections in real time without scanning DP on all 500k words."},
            {"A — Action", "Length filter |len(w)-len(q)| ≤ T + rolling-row Levenshtein DP + freq tie-break."},
            {"R — Result", String.format("%.2fx faster (%.1f%% lower latency) at 500k words with 100%% identical output.", last.speedup, last.latRedPct)},
        };
        int sy = 408;
        for (String[] s : star) {
            g.setColor(AMBER);
            g.fillRoundRect(1056, sy - 16, 134, 26, 8, 8);
            g.setColor(NAVY);
            g.setFont(new Font("SansSerif", Font.BOLD, 13));
            g.drawString(s[0], 1066, sy + 2);
            g.setColor(SLATE);
            g.setFont(new Font("SansSerif", Font.PLAIN, 15));
            g.drawString(s[1], 1204, sy + 2);
            sy += 48;
        }

        // Complexity table
        drawCard(g, 1026, 636, 838, 250, WHITE, GRID);
        g.setColor(NAVY);
        g.setFont(new Font("SansSerif", Font.BOLD, 22));
        g.drawString("Complexity & Tested Trade-Off", 1056, 676);
        String[][] tbl = {
            {"Metric", "Naive (Full Matrix)", "Optimized (Filter + Rolling)"},
            {"Total Time", "O(V × M × L)", "O(V × M × L) worst case"},
            {"DP Aux Space", "O(M × L)", "O(min(M, L))  — 2 rows"},
            {"Eliminated Words", "0% (checks all V)", String.format("~%.0f%% skipped in O(1)", last.elimPct)},
        };
        int ty = 710;
        for (int i = 0; i < tbl.length; i++) {
            g.setColor(i == 0 ? NAVY : (i % 2 == 0 ? BG : WHITE));
            g.fillRect(1056, ty - 20, 778, 32);
            g.setColor(i == 0 ? WHITE : SLATE);
            g.setFont(new Font("SansSerif", i == 0 ? Font.BOLD : Font.PLAIN, 14));
            g.drawString(tbl[i][0], 1070, ty);
            g.drawString(tbl[i][1], 1280, ty);
            g.setColor(i == 0 ? AMBER : GREEN);
            g.setFont(new Font("SansSerif", Font.BOLD, 14));
            g.drawString(tbl[i][2], 1520, ty);
            ty += 34;
        }
        g.setColor(SLATE);
        g.setFont(new Font("SansSerif", Font.PLAIN, 14));
        g.drawString("Tested Edge Case: \"recieve\" → standard Levenshtein gives relieve (d=1) > receive (d=2),", 1056, 844);
        g.drawString("showing why production engines add Damerau-Levenshtein & keyboard-proximity weighting.", 1056, 866);

        // Footer bar
        drawCard(g, 56, 916, 1808, 110, NAVY, null);
        g.setColor(AMBER);
        g.setFont(new Font("SansSerif", Font.BOLD, 19));
        g.drawString("Key Takeaways for Judges:", 88, 954);
        g.setColor(WHITE);
        g.setFont(new Font("SansSerif", Font.PLAIN, 18));
        g.drawString("•  Never silently auto-corrects: shows clickable \"Did you mean?\" banner while preserving the user's exact query.", 88, 984);
        g.drawString("•  Zero wasted guesses: mathematically proven equivalence (100% identical top-5 output verified across every test & dictionary size up to 500k).", 88, 1012);

        g.dispose();
        ImageIO.write(img, "png", out.toFile());
    }

    public static void main(String[] args) throws Exception {
        Path root = Paths.get("").toAbsolutePath();
        String json = Files.readString(root.resolve("benchmark/results_java.json"), StandardCharsets.UTF_8);
        List<Row> rows = parseResults(json);
        if (rows.isEmpty()) {
            throw new IllegalStateException("No benchmark rows parsed from benchmark/results_java.json");
        }
        Files.createDirectories(root.resolve("docs"));

        renderBenchmarkChart(rows, root.resolve("benchmark/benchmark_chart.png"));
        renderMemoryPrecisionChart(rows, root.resolve("benchmark/memory_precision_chart.png"));
        renderArchitectureDiagram(root.resolve("docs/architecture_diagram.png"));
        renderOneSlide(rows, root.resolve("docs/one_slide.png"));

        System.out.println("Generated:");
        System.out.println("  - benchmark/benchmark_chart.png");
        System.out.println("  - benchmark/memory_precision_chart.png");
        System.out.println("  - docs/architecture_diagram.png");
        System.out.println("  - docs/one_slide.png");
    }
}
