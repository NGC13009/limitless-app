package cn.net.limitless;

import java.util.ArrayList;
import java.util.List;

/**
 * 内置协议 Markdown 的轻量解析器（纯 Java，不依赖 Android），
 * 为原生 TextView 渲染提供标题、引用、列表、表格与行内样式。
 * 支持 docs/ 下协议源文件实际用到的语法：ATX 标题、引用块、
 * 有序/无序列表（含缩进嵌套）、管道表格、粗体、行内代码、
 * Markdown 链接与内联 HTML a 标签。
 */
final class LegalMarkdown {

    enum BlockType {
        HEADING, PARAGRAPH, QUOTE, LIST_ITEM, TABLE_ROW
    }

    static final class Inline {
        final String text;
        final boolean bold;
        final boolean code;
        final String linkUrl;

        Inline(String text, boolean bold, boolean code, String linkUrl) {
            this.text = text;
            this.bold = bold;
            this.code = code;
            this.linkUrl = linkUrl;
        }
    }

    static final class Block {
        final BlockType type;
        final int headingLevel;
        final String listMarker;
        final int indentLevel;
        final boolean tableHeader;
        final List<Inline> inlines;
        final List<List<Inline>> cells;

        private Block(BlockType type, int headingLevel, String listMarker,
                      int indentLevel, boolean tableHeader,
                      List<Inline> inlines, List<List<Inline>> cells) {
            this.type = type;
            this.headingLevel = headingLevel;
            this.listMarker = listMarker;
            this.indentLevel = indentLevel;
            this.tableHeader = tableHeader;
            this.inlines = inlines;
            this.cells = cells;
        }

        static Block heading(int level, List<Inline> inlines) {
            return new Block(BlockType.HEADING, level, null, 0, false,
                    inlines, null);
        }

        static Block paragraph(List<Inline> inlines) {
            return new Block(BlockType.PARAGRAPH, 0, null, 0, false,
                    inlines, null);
        }

        static Block quote(List<Inline> inlines) {
            return new Block(BlockType.QUOTE, 0, null, 0, false,
                    inlines, null);
        }

        static Block listItem(String marker, int indentLevel,
                              List<Inline> inlines) {
            return new Block(BlockType.LIST_ITEM, 0, marker, indentLevel,
                    false, inlines, null);
        }

        static Block tableRow(List<List<Inline>> cells, boolean header) {
            return new Block(BlockType.TABLE_ROW, 0, null, 0, header,
                    null, cells);
        }
    }

    private LegalMarkdown() {
    }

    static List<Block> parse(String markdown) {
        List<Block> blocks = new ArrayList<>();
        if (markdown == null || markdown.isEmpty()) {
            return blocks;
        }
        String normalized = markdown.replace("\r\n", "\n")
                .replace('\r', '\n');
        String[] lines = normalized.split("\n", -1);
        StringBuilder paragraph = new StringBuilder();
        StringBuilder quote = new StringBuilder();
        int i = 0;
        while (i < lines.length) {
            String line = lines[i];
            String trimmed = line.trim();
            if (trimmed.isEmpty()) {
                flushParagraph(blocks, paragraph);
                flushQuote(blocks, quote);
                i++;
                continue;
            }
            if (isTableLine(trimmed)) {
                flushParagraph(blocks, paragraph);
                flushQuote(blocks, quote);
                List<String> tableLines = new ArrayList<>();
                while (i < lines.length && isTableLine(lines[i].trim())) {
                    tableLines.add(lines[i].trim());
                    i++;
                }
                appendTable(blocks, tableLines);
                continue;
            }
            String quoteLine = blockquoteContent(trimmed);
            if (quoteLine != null) {
                flushParagraph(blocks, paragraph);
                if (quote.length() > 0) {
                    quote.append('\n');
                }
                quote.append(quoteLine);
                i++;
                continue;
            }
            int headingLevel = headingLevel(trimmed);
            if (headingLevel > 0) {
                flushParagraph(blocks, paragraph);
                flushQuote(blocks, quote);
                String content = trimmed.substring(headingLevel + 1).trim();
                blocks.add(Block.heading(headingLevel, parseInline(content)));
                i++;
                continue;
            }
            String[] listItem = parseListLine(line);
            if (listItem != null) {
                flushParagraph(blocks, paragraph);
                flushQuote(blocks, quote);
                blocks.add(Block.listItem(listItem[0],
                        Integer.parseInt(listItem[1]),
                        parseInline(listItem[2])));
                i++;
                continue;
            }
            flushQuote(blocks, quote);
            if (paragraph.length() > 0) {
                paragraph.append('\n');
            }
            paragraph.append(trimmed);
            i++;
        }
        flushParagraph(blocks, paragraph);
        flushQuote(blocks, quote);
        return blocks;
    }

    private static void flushParagraph(List<Block> blocks,
                                       StringBuilder paragraph) {
        if (paragraph.length() == 0) {
            return;
        }
        blocks.add(Block.paragraph(parseInline(paragraph.toString())));
        paragraph.setLength(0);
    }

    private static void flushQuote(List<Block> blocks, StringBuilder quote) {
        if (quote.length() == 0) {
            return;
        }
        blocks.add(Block.quote(parseInline(quote.toString())));
        quote.setLength(0);
    }

    private static void appendTable(List<Block> blocks,
                                    List<String> tableLines) {
        if (tableLines.isEmpty()) {
            return;
        }
        List<List<List<Inline>>> rows = new ArrayList<>();
        for (String line : tableLines) {
            rows.add(parseTableRow(line));
        }
        int start = 0;
        if (rows.size() >= 2 && isSeparatorRow(rows.get(1))) {
            blocks.add(Block.tableRow(rows.get(0), true));
            start = 2;
        }
        for (int i = start; i < rows.size(); i++) {
            if (!isSeparatorRow(rows.get(i))) {
                blocks.add(Block.tableRow(rows.get(i), false));
            }
        }
    }

    private static boolean isTableLine(String trimmed) {
        return trimmed.length() >= 2
                && trimmed.charAt(0) == '|'
                && trimmed.charAt(trimmed.length() - 1) == '|';
    }

    private static List<List<Inline>> parseTableRow(String row) {
        String inner = row.substring(1, row.length() - 1);
        String[] rawCells = inner.split("\\|", -1);
        List<List<Inline>> cells = new ArrayList<>();
        for (String raw : rawCells) {
            cells.add(parseInline(raw.trim()));
        }
        return cells;
    }

    private static boolean isSeparatorRow(List<List<Inline>> cells) {
        if (cells.isEmpty()) {
            return false;
        }
        for (List<Inline> cell : cells) {
            String text = plainText(cell).trim();
            if (!text.matches(":?-{3,}:?")) {
                return false;
            }
        }
        return true;
    }

    private static String plainText(List<Inline> inlines) {
        StringBuilder builder = new StringBuilder();
        for (Inline inline : inlines) {
            builder.append(inline.text);
        }
        return builder.toString();
    }

    private static String blockquoteContent(String trimmed) {
        if (trimmed.isEmpty() || trimmed.charAt(0) != '>') {
            return null;
        }
        String content = trimmed.substring(1);
        if (!content.isEmpty() && content.charAt(0) == ' ') {
            content = content.substring(1);
        }
        return content.trim();
    }

    private static int headingLevel(String trimmed) {
        int count = 0;
        while (count < trimmed.length() && count < 6
                && trimmed.charAt(count) == '#') {
            count++;
        }
        if (count == 0 || count >= trimmed.length()
                || trimmed.charAt(count) != ' ') {
            return 0;
        }
        return count;
    }

    private static String[] parseListLine(String line) {
        int spaces = 0;
        while (spaces < line.length() && line.charAt(spaces) == ' ') {
            spaces++;
        }
        if (spaces >= line.length()) {
            return null;
        }
        String rest = line.substring(spaces);
        int indentLevel = spaces >= 2 ? 1 : 0;

        int digits = 0;
        while (digits < rest.length() && Character.isDigit(rest.charAt(digits))) {
            digits++;
        }
        if (digits > 0 && digits + 1 < rest.length()
                && rest.charAt(digits) == '.'
                && Character.isWhitespace(rest.charAt(digits + 1))) {
            String marker = rest.substring(0, digits + 1);
            String content = rest.substring(digits + 2).trim();
            return new String[] { marker, String.valueOf(indentLevel), content };
        }

        char first = rest.charAt(0);
        if ((first == '-' || first == '*' || first == '+')
                && rest.length() > 1
                && Character.isWhitespace(rest.charAt(1))) {
            String content = rest.substring(2).trim();
            return new String[] { "•", String.valueOf(indentLevel), content };
        }
        return null;
    }

    private static List<Inline> parseInline(String text) {
        List<Inline> out = new ArrayList<>();
        if (text == null || text.isEmpty()) {
            return out;
        }
        StringBuilder plain = new StringBuilder();
        int i = 0;
        while (i < text.length()) {
            char c = text.charAt(i);
            if (text.startsWith("<a ", i)) {
                int tagEnd = text.indexOf('>', i);
                int close = tagEnd < 0 ? -1 : text.indexOf("</a>", tagEnd + 1);
                if (tagEnd > 0 && close > 0) {
                    String tag = text.substring(i, tagEnd + 1);
                    String href = extractAttribute(tag, "href");
                    if (href != null && !href.isEmpty()) {
                        flushPlain(out, plain);
                        String label = text.substring(tagEnd + 1, close);
                        out.add(new Inline(label, false, false, href));
                        i = close + 4;
                        continue;
                    }
                }
            }
            if (c == '[') {
                int labelEnd = text.indexOf("](", i + 1);
                if (labelEnd > i) {
                    int urlEnd = text.indexOf(')', labelEnd + 2);
                    if (urlEnd > labelEnd + 2) {
                        String label = text.substring(i + 1, labelEnd);
                        String url = text.substring(labelEnd + 2, urlEnd).trim();
                        if (!url.isEmpty()) {
                            flushPlain(out, plain);
                            out.add(new Inline(label, false, false, url));
                            i = urlEnd + 1;
                            continue;
                        }
                    }
                }
            }
            if (c == '*' && i + 1 < text.length()
                    && text.charAt(i + 1) == '*') {
                int end = text.indexOf("**", i + 2);
                if (end > i + 2) {
                    flushPlain(out, plain);
                    out.add(new Inline(text.substring(i + 2, end), true,
                            false, null));
                    i = end + 2;
                    continue;
                }
            }
            if (c == '`') {
                int end = text.indexOf('`', i + 1);
                if (end > i + 1) {
                    flushPlain(out, plain);
                    out.add(new Inline(text.substring(i + 1, end), false,
                            true, null));
                    i = end + 1;
                    continue;
                }
            }
            plain.append(c);
            i++;
        }
        flushPlain(out, plain);
        return out;
    }

    private static void flushPlain(List<Inline> out, StringBuilder plain) {
        if (plain.length() > 0) {
            out.add(new Inline(plain.toString(), false, false, null));
            plain.setLength(0);
        }
    }

    private static String extractAttribute(String tag, String name) {
        String key = name + "=\"";
        int start = tag.indexOf(key);
        if (start < 0) {
            return null;
        }
        start += key.length();
        int end = tag.indexOf('"', start);
        if (end < 0) {
            return null;
        }
        return tag.substring(start, end);
    }
}
