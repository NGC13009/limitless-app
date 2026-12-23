package cn.net.limitless;

import java.io.IOException;
import java.nio.charset.StandardCharsets;
import java.nio.file.Files;
import java.nio.file.Path;
import java.nio.file.Paths;
import java.util.ArrayList;
import java.util.List;

/**
 * 宿主机端对 LegalMarkdown 解析器的检查（不依赖 Android）。
 * 由 tools/verify_legal_pages.py 使用普通 javac/java 编译并运行；
 * 参数为 docs/ 下两份协议 Markdown 的路径时，同时校验真实协议内容。
 */
public final class LegalMarkdownTest {

    private static int failures;

    private LegalMarkdownTest() {
    }

    private static void check(String name, boolean ok) {
        if (!ok) {
            failures++;
            System.out.println("FAIL  " + name);
        } else {
            System.out.println("PASS  " + name);
        }
    }

    private static String textOf(List<LegalMarkdown.Inline> inlines) {
        StringBuilder builder = new StringBuilder();
        for (LegalMarkdown.Inline inline : inlines) {
            builder.append(inline.text);
        }
        return builder.toString();
    }

    private static List<String> linksOf(List<LegalMarkdown.Block> blocks) {
        List<String> urls = new ArrayList<>();
        for (LegalMarkdown.Block block : blocks) {
            if (block.inlines != null) {
                collectLinks(block.inlines, urls);
            }
            if (block.cells != null) {
                for (List<LegalMarkdown.Inline> cell : block.cells) {
                    collectLinks(cell, urls);
                }
            }
        }
        return urls;
    }

    private static void collectLinks(List<LegalMarkdown.Inline> inlines,
                                     List<String> urls) {
        for (LegalMarkdown.Inline inline : inlines) {
            if (inline.linkUrl != null) {
                urls.add(inline.linkUrl);
            }
        }
    }

    private static boolean hasRawMarkdown(List<LegalMarkdown.Block> blocks) {
        for (LegalMarkdown.Block block : blocks) {
            if (block.inlines != null && rawIn(block.inlines)) {
                return true;
            }
            if (block.cells != null) {
                for (List<LegalMarkdown.Inline> cell : block.cells) {
                    if (rawIn(cell)) {
                        return true;
                    }
                }
            }
        }
        return false;
    }

    private static boolean rawIn(List<LegalMarkdown.Inline> inlines) {
        for (LegalMarkdown.Inline inline : inlines) {
            if (inline.linkUrl == null
                    && (inline.text.contains("**")
                    || inline.text.contains("](")
                    || inline.text.contains("<a ")
                    || inline.text.contains("`"))) {
                return true;
            }
        }
        return false;
    }

    private static void testSample() {
        String markdown = "# 标题\n\n"
                + "> 引用一行  \n> 第二行\n\n"
                + "1. 第一项 **重点** 与 `code`\n"
                + "2. 第二项 [链接](https://example.com/a)\n\n"
                + "- 无序\n"
                + "    - 嵌套\n\n"
                + "<a href=\"https://limitless.net.cn/?p=4960\" "
                + "class=\"card-link\">关于</a>\n\n"
                + "| 权限 | 名称 |\n"
                + "| --- | --- |\n"
                + "| `INTERNET` | 联网权限 |\n";
        List<LegalMarkdown.Block> blocks = LegalMarkdown.parse(markdown);

        check("heading, quote, lists, paragraph and table blocks parsed",
                blocks.size() == 9
                        && blocks.get(0).type == LegalMarkdown.BlockType.HEADING
                        && blocks.get(0).headingLevel == 1
                        && "标题".equals(textOf(blocks.get(0).inlines))
                        && blocks.get(1).type == LegalMarkdown.BlockType.QUOTE
                        && "引用一行\n第二行".equals(textOf(blocks.get(1).inlines))
                        && blocks.get(2).type == LegalMarkdown.BlockType.LIST_ITEM
                        && "1.".equals(blocks.get(2).listMarker)
                        && blocks.get(2).indentLevel == 0
                        && blocks.get(3).type == LegalMarkdown.BlockType.LIST_ITEM
                        && "2.".equals(blocks.get(3).listMarker)
                        && blocks.get(4).type == LegalMarkdown.BlockType.LIST_ITEM
                        && "•".equals(blocks.get(4).listMarker)
                        && blocks.get(5).type == LegalMarkdown.BlockType.LIST_ITEM
                        && "•".equals(blocks.get(5).listMarker)
                        && blocks.get(5).indentLevel == 1
                        && blocks.get(6).type == LegalMarkdown.BlockType.PARAGRAPH
                        && blocks.get(7).type == LegalMarkdown.BlockType.TABLE_ROW
                        && blocks.get(8).type == LegalMarkdown.BlockType.TABLE_ROW);

        boolean bold = false;
        boolean code = false;
        boolean link = false;
        for (LegalMarkdown.Inline inline : blocks.get(2).inlines) {
            if (inline.bold && "重点".equals(inline.text)) {
                bold = true;
            }
            if (inline.code && "code".equals(inline.text)) {
                code = true;
            }
        }
        for (LegalMarkdown.Inline inline : blocks.get(3).inlines) {
            if ("链接".equals(inline.text)
                    && "https://example.com/a".equals(inline.linkUrl)) {
                link = true;
            }
        }
        check("inline bold, code and markdown link spans parsed",
                bold && code && link);

        boolean htmlLink = false;
        for (LegalMarkdown.Inline inline : blocks.get(6).inlines) {
            if ("关于".equals(inline.text)
                    && "https://limitless.net.cn/?p=4960".equals(inline.linkUrl)) {
                htmlLink = true;
            }
        }
        check("inline HTML anchor is converted into a link", htmlLink);

        LegalMarkdown.Block headerRow = blocks.get(7);
        LegalMarkdown.Block dataRow = null;
        for (LegalMarkdown.Block block : blocks) {
            if (block.type == LegalMarkdown.BlockType.TABLE_ROW
                    && !block.tableHeader) {
                dataRow = block;
            }
        }
        check("table separator is dropped and header/data rows are split",
                headerRow.tableHeader && headerRow.cells.size() == 2
                        && dataRow != null && !dataRow.tableHeader
                        && dataRow.cells.size() == 2
                        && "权限".equals(textOf(headerRow.cells.get(0)))
                        && "INTERNET".equals(textOf(dataRow.cells.get(0)))
                        && "联网权限".equals(textOf(dataRow.cells.get(1))));
        check("sample leaves no raw markdown markers behind",
                !hasRawMarkdown(blocks));
    }

    private static void testRealDocument(String label, Path path,
                                         int expectedH1, int expectedH2,
                                         List<String> expectedLinks)
            throws IOException {
        String markdown = new String(Files.readAllBytes(path),
                StandardCharsets.UTF_8);
        List<LegalMarkdown.Block> blocks = LegalMarkdown.parse(markdown);
        int h1 = 0;
        int h2 = 0;
        int tableHeaders = 0;
        int tableRows = 0;
        for (LegalMarkdown.Block block : blocks) {
            if (block.type == LegalMarkdown.BlockType.HEADING) {
                if (block.headingLevel == 1) {
                    h1++;
                } else if (block.headingLevel == 2) {
                    h2++;
                }
            }
            if (block.type == LegalMarkdown.BlockType.TABLE_ROW) {
                if (block.tableHeader) {
                    tableHeaders++;
                } else {
                    tableRows++;
                }
            }
        }
        List<String> links = linksOf(blocks);
        check(label + " headings parsed",
                h1 == expectedH1 && h2 == expectedH2);
        check(label + " leaves no raw markdown markers behind",
                !hasRawMarkdown(blocks));
        boolean allLinks = true;
        for (String expected : expectedLinks) {
            if (!links.contains(expected)) {
                allLinks = false;
            }
        }
        check(label + " links parsed", allLinks);
        if ("privacy policy".equals(label)) {
            check("privacy permission table keeps header and three data rows",
                    tableHeaders == 1 && tableRows == 3);
        }
    }

    public static void main(String[] args) throws Exception {
        testSample();

        if (args.length >= 2) {
            List<String> userLinks = new ArrayList<>();
            userLinks.add("https://limitless.net.cn/?p=4961");
            userLinks.add("https://limitless.net.cn/");
            userLinks.add("https://limitless.net.cn/?p=4960");
            userLinks.add("mailto:ngc1300@limitless.net.cn");
            testRealDocument("user agreement", Paths.get(args[0]), 1, 6, userLinks);

            List<String> privacyLinks = new ArrayList<>();
            privacyLinks.add("https://limitless.net.cn/?p=4959");
            privacyLinks.add("https://limitless.net.cn/");
            privacyLinks.add("https://limitless.net.cn/?p=4960");
            privacyLinks.add("https://limitless.net.cn/?p=37");
            privacyLinks.add("https://limitless.net.cn/forDown/LAPP/");
            privacyLinks.add("mailto:ngc1300@limitless.net.cn");
            testRealDocument("privacy policy", Paths.get(args[1]), 1, 11, privacyLinks);
        }

        if (failures == 0) {
            System.out.println("ALL PASS");
        } else {
            System.out.println(failures + " FAIL");
            System.exit(1);
        }
    }
}
