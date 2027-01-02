# Compatibility ledger

Target **100% of CPython 3.12.16**. No project-wide percentage is available. The full inventory is open. This ledger records the [bootstrap evidence](findings/bootstrap.md) for [Coral](../src/coral.blood), exercised with [fixed inputs](../tests/cases.json) and [generated inputs](../scripts/oracle.py). Reproduce with `scripts/coral verify`.

| Surface | Current scope | Matched / inventory | Different | Unsupported | Skipped | Untested |
| --- | --- | --- | --- | --- | --- | --- |
| Native [M2 execution](findings/m2-execution.md) command | exact exit and both streams, including M0 | 287 / 287 | 0 | 0 | 0 | 0 |
| Native M2 file | same sources and file-specific locations | 287 / 287 | 0 | 0 | 0 | 0 |
| Native M2 transcripts | both modes, pause and counting combinations | 2296 / 2296 | 0 | 0 | 0 | 0 |
| Native M2 source spans | mapped events across both modes | 3620 / 3620 | 0 | 0 | 0 | 0 |
| Native M2 exception graphs | escaping runtime exceptions in both modes | 136 / 136 | 0 | 0 | 0 | 0 |
| M2 bounded API controls | historical refusals, no Python parity credit | 54 / 54 | 0 | 0 | 0 | 0 |
| Native M2 subclass probes | two user-defined reflected methods in both modes | 0 / 4 | 0 | 4 | 0 | 0 |
| VM stdout | bounded positive arithmetic | 115 / 115 | 0 | 0 | 0 | 0 |
| Native CLI `-c` | same inputs, stdout, stderr, exit | 115 / 115 | 0 | 0 | 0 | 0 |
| Native file | two-print smoke program | 1 / 1 | 0 | 0 | 0 | 0 |
| Native CLI [exploratory probes](findings/bootstrap.md) | including M2 promotion and power | 5 / 6 | 0 | 1 | 0 | 0 |
| VM [source maps](findings/m1-02.md) | 34 maps and 14 rejection cases | 48 / 48 | 0 | 0 | 0 | 0 |
| Native [source maps](findings/m1-02.md) | same inputs via Blood tests | 48 / 48 | 0 | 0 | 0 | 0 |
| Native [AST model](findings/m1-07.md) | hand-built trees, target subtree and unary chains | 7 / 7 | 0 | 0 | 0 | 0 |
| VM [tokenizer](findings/m1-03.md) | 753 records in 106 streams, two reference exceptions | 106 / 108 | 0 | 0 | 2 | 0 |
| Native [tokenizer](findings/m1-03.md) | same inventory via Blood tests | 106 / 108 | 0 | 0 | 2 | 0 |
| VM [layout](findings/m1-04.md) | 692 records in 35 programs and 12 rejection categories | 47 / 47 | 0 | 0 | 0 | 0 |
| Native [layout](findings/m1-04.md) | same inventory via Blood tests | 47 / 47 | 0 | 0 | 0 | 0 |
| VM [literal forms](findings/m1-05.md) | 94 valid, 24 compile rejections | 118 / 118 | 0 | 0 | 0 | 0 |
| Native [literal forms](findings/m1-05.md) | same inventory via Blood tests | 118 / 118 | 0 | 0 | 0 | 0 |
| VM [f-string scanner](findings/m1-06.md) | 837 records and 20 rejects | 78 / 78 | 0 | 0 | 0 | 0 |
| Native [f-string scanner](findings/m1-06.md) | same inventory via Blood tests | 78 / 78 | 0 | 0 | 0 | 0 |
| Native [parsed AST](findings/m1-08.md) | print modules, eight rejected inputs skipped | 131 / 143 | 0 | 4 | 8 | 0 |
| Native parser command | stdout, stderr and exit | 140 / 141 | 0 | 1 | 0 | 0 |
| Native parser file | includes two byte-only cases | 142 / 143 | 0 | 1 | 0 | 0 |
| Native [DIAG](findings/m1-11.md) | structured errors, 3 valid controls excluded | 45 / 45 | 0 | 0 | 0 | 0 |
| VM DIAG | serialized error records | 45 / 45 | 0 | 0 | 0 | 0 |
| Native file DIAG | exact stderr, stdout and exit | 41 / 41 | 0 | 0 | 0 | 0 |
| Native command DIAG | exact stderr, stdout and exit | 38 / 38 | 0 | 0 | 0 | 0 |
| Native contextual diagnostics | 509 contextual failures, 25 earlier errors and 87 controls | 621 / 621 | 0 | 0 | 0 | 0 |
| VM contextual diagnostics | serialized results, AST-only and context checks | 621 / 621 | 0 | 0 | 0 | 0 |
| Native file contextual diagnostics | exact status and both streams | 288 / 288 | 0 | 0 | 0 | 0 |
| Native command contextual diagnostics | eligible UTF-8 commands | 283 / 283 | 0 | 0 | 0 | 0 |
| Native contextual execution controls | valid programs outside M0, file and command | 0 / 86 | 0 | 86 | 0 | 0 |
| Native reserved targets | 175 contextual failures, 4 earlier errors and 38 controls | 217 / 217 | 0 | 0 | 0 | 0 |
| VM reserved targets | serialized diagnostics and context checks | 217 / 217 | 0 | 0 | 0 | 0 |
| Native file reserved targets | exact status and both streams | 107 / 107 | 0 | 0 | 0 | 0 |
| Native command reserved targets | exact status and both streams | 107 / 107 | 0 | 0 | 0 | 0 |
| Native target execution controls | valid programs outside M0, file and command | 0 / 40 | 0 | 40 | 0 | 0 |
| Native parser diagnostics | 320 failures, 54 accepted trees across three modes | 374 / 374 | 0 | 0 | 0 | 0 |
| VM parser diagnostics | serialized failures or accepted parse and context | 374 / 374 | 0 | 0 | 0 | 0 |
| Native file parser diagnostics | exact stderr, stdout and exit | 210 / 210 | 0 | 0 | 0 | 0 |
| Native command parser diagnostics | exact stderr, stdout and exit | 210 / 210 | 0 | 0 | 0 | 0 |
| Native competing faults | 96 parser, 104 scanner and 48 decoder errors | 248 / 248 | 0 | 0 | 0 | 0 |
| VM competing faults | serialized exception records | 248 / 248 | 0 | 0 | 0 | 0 |
| Native file competing faults | exact status and both streams | 248 / 248 | 0 | 0 | 0 | 0 |
| Native command competing faults | UTF-8 arguments only | 144 / 144 | 0 | 0 | 0 | 0 |
| Native trailing comments | 270 exact parser exceptions and 30 accepted trees | 300 / 300 | 0 | 0 | 0 | 0 |
| VM trailing comments | serialized failures or accepted parse and context | 300 / 300 | 0 | 0 | 0 | 0 |
| Native file trailing comments | 278 refusals and 22 inert files | 300 / 300 | 0 | 0 | 0 | 0 |
| Native command trailing comments | UTF-8 arguments only | 72 / 72 | 0 | 0 | 0 | 0 |
| Native compound headers | 864 parser exceptions across four roots and 12 accepted trees | 876 / 876 | 0 | 0 | 0 | 0 |
| VM compound headers | serialized failures or accepted parse and context | 876 / 876 | 0 | 0 | 0 | 0 |
| Native file compound headers | exact status and both streams | 216 / 216 | 0 | 0 | 0 | 0 |
| Native command compound headers | exact status and both streams | 216 / 216 | 0 | 0 | 0 | 0 |
| Native indirect UTF-8 | structured byte compilation errors | 370 / 370 | 0 | 0 | 0 | 0 |
| VM indirect UTF-8 | serialized byte compilation errors | 370 / 370 | 0 | 0 | 0 | 0 |
| Native file indirect UTF-8 | includes 93 incremental decoder tracebacks | 370 / 370 | 0 | 0 | 0 | 0 |
| Native handler retries | exact exceptions from both byte compilation requests | 444 / 444 | 0 | 0 | 0 | 0 |
| VM handler retries | serialized byte compilation errors | 444 / 444 | 0 | 0 | 0 | 0 |
| Native file handler retries | includes 180 decoder tracebacks | 444 / 444 | 0 | 0 | 0 | 0 |
| Native generated diagnostics | decode and scan errors | 178 / 178 | 0 | 0 | 0 | 0 |
| VM generated diagnostics | serialized error records | 178 / 178 | 0 | 0 | 0 | 0 |
| Native file generated diagnostics | exact stderr, stdout and exit | 178 / 178 | 0 | 0 | 0 | 0 |
| Native command generated diagnostics | excludes byte-only cases | 153 / 153 | 0 | 0 | 0 | 0 |
| Native malformed UTF-8 | structured decoder errors | 240 / 240 | 0 | 0 | 0 | 0 |
| VM malformed UTF-8 | serialized decoder errors | 240 / 240 | 0 | 0 | 0 | 0 |
| Native file malformed UTF-8 | exact stderr, stdout and exit | 240 / 240 | 0 | 0 | 0 | 0 |
| Native [diagnostic ordering](findings/m1-11.md) | full exceptions and accepted ASTs | 254 / 254 | 0 | 0 | 0 | 0 |
| VM diagnostic ordering | serialized failures, accepted parse and context | 254 / 254 | 0 | 0 | 0 | 0 |
| Native file diagnostic ordering | all streams and exit, including accepted no-op files | 254 / 254 | 0 | 0 | 0 | 0 |
| Native command diagnostic ordering | eligible negatives | 70 / 70 | 0 | 0 | 0 | 0 |
| Native file header API | byte compilation, exact trees or exceptions | 221 / 221 | 0 | 0 | 0 | 0 |
| VM file header API | parse and context or serialized error | 221 / 221 | 0 | 0 | 0 | 0 |
| Native file header CLI | 150 refusals and 71 successful files | 221 / 221 | 0 | 0 | 0 | 0 |
| Native [eval AST](findings/m1-09.md) | expressions through strings, 176 invalid skipped | 1290 / 1466 | 0 | 0 | 176 | 0 |
| VM [eval classification](findings/m1-09.md) | parse acceptance and context checks, 176 generic refusals excluded | 1290 / 1466 | 0 | 0 | 176 | 0 |
| Native and VM [grammar witnesses](findings/m1-12-arms.md) | complete exec trees per engine including compile-only errors | 158 / 158 | 0 | 0 | 0 | 0 |
| Native and VM grammar witnesses | classifications and diagnostics per engine across two masks | 468 / 468 | 0 | 0 | 0 | 0 |
| Native file grammar witnesses | negative source status and both streams | 78 / 78 | 0 | 0 | 0 | 0 |
| Native command grammar witnesses | negative source status and both streams | 78 / 78 | 0 | 0 | 0 | 0 |
| Native and VM [additional grammar witnesses](findings/m1-12-further.md) | complete exec trees per engine including compile-only errors | 348 / 348 | 0 | 0 | 0 | 0 |
| Native and VM additional grammar token streams | public token records per engine on 348 parsed sources | 3953 / 3953 | 0 | 0 | 0 | 0 |
| Native and VM additional grammar witnesses | classifications and diagnostics per engine across two masks | 1014 / 1014 | 0 | 0 | 0 | 0 |
| Native file additional grammar witnesses | negative source status and both streams | 169 / 169 | 0 | 0 | 0 | 0 |
| Native command additional grammar witnesses | negative source status and both streams | 169 / 169 | 0 | 0 | 0 | 0 |
| Native and VM [ordinary alternatives](findings/m1-12-ordinary.md) | whole trees per engine in four modes | 234 / 234 | 0 | 0 | 0 | 0 |
| Native and VM ordinary alternative tokens | public token records per engine | 2429 / 2429 | 0 | 0 | 0 | 0 |
| Native and VM ordinary alternatives | classifications and diagnostics per engine | 681 / 681 | 0 | 0 | 0 | 0 |
| Native ordinary alternatives | file and command negatives per lane | 76 / 76 | 0 | 0 | 0 | 0 |
| Native and VM [recovery operands](findings/m1-12-retry-arms.md) | repaired trees per engine | 24 / 24 | 0 | 0 | 0 | 0 |
| Native and VM recovery tokens | public streams including missing commas | 48 / 48 | 0 | 0 | 0 | 0 |
| Native and VM recovery requests | classifications and diagnostics per engine | 84 / 84 | 0 | 0 | 0 | 0 |
| Native recovery operands | negative files and commands per lane | 6 / 6 | 0 | 0 | 0 | 0 |
| Native and VM [expression retries](findings/m1-12-expression-retries.md) | repaired trees per engine | 16 / 16 | 0 | 0 | 0 | 0 |
| Native and VM expression retry tokens | public token streams per engine | 60 / 60 | 0 | 0 | 0 | 0 |
| Native and VM expression retry requests | classifications and diagnostics per engine | 105 / 105 | 0 | 0 | 0 | 0 |
| Native expression retries | negative files and commands per lane | 11 / 11 | 0 | 0 | 0 | 0 |
| Native and VM [constructed schema](findings/m1-12-schema-diagnostics.md) | source-unreachable states across constructed trees | 152 / 152 | 0 | 0 | 0 | 0 |
| Native and VM constructed tree comparisons | four constructed trees and one parsed control per engine | 5 / 5 | 0 | 0 | 0 | 0 |
| Native and VM [diagnostic grammar](findings/m1-12-schema-diagnostics.md) | repaired exec trees per engine | 64 / 64 | 0 | 0 | 0 | 0 |
| Native and VM diagnostic grammar streams | public token streams per engine | 128 / 128 | 0 | 0 | 0 | 0 |
| Native and VM diagnostic grammar requests | classification and diagnostic wires per engine | 256 / 256 | 0 | 0 | 0 | 0 |
| Native diagnostic grammar | negative files and commands per lane | 64 / 64 | 0 | 0 | 0 | 0 |
| Native and VM [signature retries](findings/m1-12-grammar-inventory.md) | classifications and diagnostics per engine | 160 / 160 | 0 | 0 | 0 | 0 |
| Native and VM display retries | classifications and diagnostics per engine | 160 / 160 | 0 | 0 | 0 | 0 |
| Native and VM statement retries | classifications and diagnostics per engine | 144 / 144 | 0 | 0 | 0 | 0 |
| Native and VM field retries | classifications and diagnostics per engine | 72 / 72 | 0 | 0 | 0 | 0 |
| Native and VM field retry public streams | public streams per engine, 12 strict refusals separate | 36 / 36 | 0 | 0 | 0 | 0 |
| Native and VM type comment retries | requests per flag setting per engine | 24 / 24 | 0 | 0 | 0 | 0 |
| Native and VM prompt sessions | structural events per session, no exact error claim | 36 / 36 | 0 | 0 | 0 | 0 |
| Native and VM prompt trees | complete trees including 45 synthetic passes | 72 / 72 | 0 | 0 | 0 | 0 |
| Native and VM prompt single controls | three trees and 32 refusals, string mode | 35 / 35 | 0 | 0 | 0 | 0 |
| Native and VM [Shift-JIS and Big5](findings/m1-12-multibyte.md) | pair lookup slots per engine, including holes | 65536 / 65536 | 0 | 0 | 0 | 0 |
| Native and VM multibyte strict sources | single bytes and six coordinate maps per engine | 518 / 518 | 0 | 0 | 0 | 0 |
| Native and VM multibyte frontend | valid trees and token streams per engine | 64 / 64 | 0 | 0 | 0 | 0 |
| Native and VM multibyte API | classifications and diagnostic wires per engine | 214 / 214 | 0 | 0 | 0 | 0 |
| Native multibyte files | arithmetic and rejection streams, including NUL, runtime gaps | 132 / 144 | 0 | 12 | 0 | 0 |
| Native multibyte command | text with coding comments | 12 / 12 | 0 | 0 | 0 | 0 |
| Native and VM [single-byte sources](findings/m1-12-single-byte.md) | 512 strict source records and four coordinate maps per engine | 516 / 516 | 0 | 0 | 0 | 0 |
| Native and VM single-byte frontend | complete valid trees and token streams per engine | 294 / 294 | 0 | 0 | 0 | 0 |
| Native and VM single-byte API | classifications and diagnostic wires per engine | 619 / 619 | 0 | 0 | 0 | 0 |
| Native single-byte files | status and both streams, 42 positive and 84 negative | 126 / 126 | 0 | 0 | 0 | 0 |
| Native single-byte cookie commands | decoded text, status and both streams | 14 / 14 | 0 | 0 | 0 | 0 |
| Native and VM function type comments | 14 trees and six rejection classifications per engine | 20 / 20 | 0 | 0 | 0 | 0 |
| Native and VM function type-comment tokens | complete streams per engine | 5 / 5 | 0 | 0 | 0 | 0 |
| Native and VM Windows-1252 and controls | valid trees and token streams per engine | 145 / 145 | 0 | 0 | 0 | 0 |
| Native Windows-1252 and controls | API calls with exact exception or absence | 331 / 331 | 0 | 0 | 0 | 0 |
| VM Windows-1252 and controls | classifications and diagnostic wires against native | 331 / 331 | 0 | 0 | 0 | 0 |
| Native Windows-1252 file diagnostics | file negatives including NUL | 23 / 23 | 0 | 0 | 0 | 0 |
| Native Windows-1252 arithmetic and pass | complete file results | 24 / 24 | 0 | 0 | 0 | 0 |
| Native Windows-1252 atomic refusal | complete file results | 84 / 84 | 0 | 0 | 0 | 0 |
| Native [ordinary names](findings/m1-12-ordinary-names.md) and [lookup](findings/m1-12-name-locality.md) | valid trees and token streams | 72 / 72 | 0 | 0 | 0 | 0 |
| Native ordinary names | AST-only and ordinary exceptions | 21 / 21 | 0 | 0 | 0 | 0 |
| VM ordinary names | classification and diagnostics | 147 / 147 | 0 | 0 | 0 | 0 |
| Native [formatted text](findings/m1-12-formatted-text.md) | text, sibling and control trees with tokens | 88 / 88 | 0 | 0 | 0 | 0 |
| Native formatted text | AST-only and ordinary exceptions | 21 / 21 | 0 | 0 | 0 | 0 |
| VM formatted text | classifications and diagnostics | 175 / 175 | 0 | 0 | 0 | 0 |
| Native formatted combinations | valid AST and compilation checks across two masks | 16 / 16 | 0 | 0 | 0 | 0 |
| Native and VM [named fields](findings/m1-12-named-fields.md) | valid trees and token streams per engine | 105 / 105 | 0 | 0 | 0 | 0 |
| Native and VM named fields | classifications and diagnostics per engine | 240 / 240 | 0 | 0 | 0 | 0 |
| Native named fields | execution with print prefix, file and command | 0 / 180 | 0 | 180 | 0 | 0 |
| Native [debug fields](findings/m1-12-debug-spelling.md) | trees and token records | 100 / 100 | 0 | 0 | 0 | 0 |
| VM debug fields | classification and diagnostics | 175 / 175 | 0 | 0 | 0 | 0 |
| Native two-spec debug | exact ValueError, frontend refusal | 4 / 4 | 0 | 0 | 0 | 0 |
| File stream boundary | partial UTF-8 after literal | 9 / 9 | 0 | 0 | 0 | 0 |
| Native [simple statements](findings/m1-10.md) | full AST and context, 104 generic refusals excluded | 292 / 396 | 0 | 0 | 104 | 0 |
| VM [simple statements](findings/m1-10.md) | same inputs, parse and context classification only | 292 / 396 | 0 | 0 | 104 | 0 |
| Native [compound statements](findings/m1-10.md) | AST and context, 111 generic refusals excluded | 202 / 313 | 0 | 0 | 111 | 0 |
| VM [compound statements](findings/m1-10.md) | same inputs, parse and context classification only | 202 / 313 | 0 | 0 | 111 | 0 |
| Native [definitions](findings/m1-10.md) | full AST and context, 83 generic refusals excluded | 342 / 425 | 0 | 0 | 83 | 0 |
| VM [definitions](findings/m1-10.md) | same inputs, parse and context classification only | 342 / 425 | 0 | 0 | 83 | 0 |
| Native [imports and future directives](findings/m1-10.md) | AST, context and effective future flags, 92 generic refusals excluded | 254 / 346 | 0 | 0 | 92 | 0 |
| VM [imports and future directives](findings/m1-10.md) | same inputs, parse and context classification only | 254 / 346 | 0 | 0 | 92 | 0 |
| Native [structural patterns](findings/m1-10.md) | AST and context, 106 generic refusals excluded | 595 / 701 | 0 | 0 | 106 | 0 |
| VM [structural patterns](findings/m1-10.md) | same inputs, parse and context classification only | 595 / 701 | 0 | 0 | 106 | 0 |
| Native [entry options](findings/m1-10.md) | requests with full trees, context and applicable flags | 1286 / 1938 | 0 | 0 | 652 | 0 |
| VM [entry options](findings/m1-10.md) | request classification and applicable flags | 1286 / 1938 | 0 | 0 | 652 | 0 |
| [Feature version wrapper](findings/m1-10.md) | invalid major and argument type, reference only | 0 / 2 | 0 | 2 | 0 | 0 |
| Native [installed modules](findings/m1-12.md) | trees, public token records and compile flags, exec | 682 / 682 | 0 | 0 | 0 | 0 |
| Native installed mutations | valid trees, token records and flags | 208 / 208 | 0 | 0 | 0 | 0 |
| Native invalid mutations | compile exception fields | 475 / 475 | 0 | 0 | 0 | 0 |
| Native [dictionary and handler](findings/m1-12-keys.md) | valid trees and public tokens | 32 / 32 | 0 | 0 | 0 | 0 |
| Native dictionary and handler | both diagnostic masks where applicable | 188 / 188 | 0 | 0 | 0 | 0 |
| VM dictionary and handler | classifications and diagnostics against native | 188 / 188 | 0 | 0 | 0 | 0 |
| Native dictionary and handler file | status and both streams | 26 / 26 | 0 | 0 | 0 | 0 |
| Native dictionary and handler command | status and both streams | 26 / 26 | 0 | 0 | 0 | 0 |
| Native [continued deletion](findings/m1-12-recalled.md) | valid trees and tokens | 24 / 24 | 0 | 0 | 0 | 0 |
| Native continued deletion errors | negative diagnostics per mask | 186 / 186 | 0 | 0 | 0 | 0 |
| VM continued deletion | classifications and diagnostics against native | 420 / 420 | 0 | 0 | 0 | 0 |
| Native continued deletion file | status and both streams | 96 / 96 | 0 | 0 | 0 | 0 |
| Native continued deletion command | exec negatives, 56 unavailable as UTF-8 | 40 / 96 | 0 | 0 | 56 | 0 |
| Native [deletion and grouped conditions](findings/m1-12-deletion.md) | valid trees, contexts and tokens | 48 / 48 | 0 | 0 | 0 | 0 |
| Native deletion and grouped condition errors | negative diagnostics per mask | 108 / 108 | 0 | 0 | 0 | 0 |
| VM deletion and grouped conditions | classifications and diagnostics against native | 312 / 312 | 0 | 0 | 0 | 0 |
| Native deletion and grouped condition CLI | status and both streams per lane | 59 / 59 | 0 | 0 | 0 | 0 |
| Native [reduced diagnostics](findings/m1-12-items.md) | distinct deletion results, compile exception fields | 96 / 96 | 0 | 0 | 0 | 0 |
| Native missing items | valid trees and tokens | 33 / 33 | 0 | 0 | 0 | 0 |
| Native missing item errors | AST-only and ordinary negative records | 88 / 88 | 0 | 0 | 0 | 0 |
| VM missing items | classifications and diagnostics against native | 148 / 148 | 0 | 0 | 0 | 0 |
| Native missing item file and command | exit and both streams per lane | 16 / 16 | 0 | 0 | 0 | 0 |
| Native [competing delimiters](findings/m1-12-close.md) | valid trees and tokens | 28 / 28 | 0 | 0 | 0 | 0 |
| Native competing delimiters | exception fields per mask | 156 / 156 | 0 | 0 | 0 | 0 |
| VM competing delimiters | classification and diagnostic records against native | 368 / 368 | 0 | 0 | 0 | 0 |
| Native competing delimiters file and command | exit and both streams per lane | 64 / 64 | 0 | 0 | 0 | 0 |
| Native [completed expressions](findings/m1-12-expressions.md) | valid trees and tokens | 66 / 66 | 0 | 0 | 0 | 0 |
| Native completed expressions | exception fields per mask | 132 / 132 | 0 | 0 | 0 | 0 |
| VM completed expressions | classification and diagnostic records against native | 396 / 396 | 0 | 0 | 0 | 0 |
| Native completed expressions file and command | exit and both streams per lane | 53 / 53 | 0 | 0 | 0 | 0 |
| Native [adjacent expressions](findings/m1-12-adjacent.md) | valid trees and tokens | 57 / 57 | 0 | 0 | 0 | 0 |
| Native adjacent expressions | exception fields per mask | 143 / 143 | 0 | 0 | 0 | 0 |
| VM adjacent expressions | classification and diagnostic records against native | 400 / 400 | 0 | 0 | 0 | 0 |
| Native adjacent expressions file and command | exit and both streams per lane | 61 / 61 | 0 | 0 | 0 | 0 |
| Native [function signatures](findings/m1-12-signatures.md) | valid trees and tokens | 68 / 68 | 0 | 0 | 0 | 0 |
| Native function signatures | exception fields per mask | 204 / 204 | 0 | 0 | 0 | 0 |
| VM function signatures | classifications and diagnostics | 544 / 544 | 0 | 0 | 0 | 0 |
| Native function signatures file and command | exit and both streams per lane | 108 / 108 | 0 | 0 | 0 | 0 |
| Native [condition assignments](findings/m1-12-conditions.md) | AST-only exceptions | 119 / 119 | 0 | 0 | 0 | 0 |
| Native condition assignments compile | ordinary exceptions | 119 / 119 | 0 | 0 | 0 | 0 |
| Native condition neighbors | valid trees and tokens | 68 / 68 | 0 | 0 | 0 | 0 |
| Native condition files | atomic refusals | 61 / 61 | 0 | 0 | 0 | 0 |
| Native condition commands | atomic refusals | 61 / 61 | 0 | 0 | 0 | 0 |
| VM condition assignments | classifications and diagnostics against native | 374 / 374 | 0 | 0 | 0 | 0 |
| Native [unclosed headers](findings/m1-12-headers.md) | AST-only exceptions | 77 / 77 | 0 | 0 | 0 | 0 |
| Native unclosed headers compile | ordinary exceptions | 77 / 77 | 0 | 0 | 0 | 0 |
| Native header neighbors | valid trees and tokens | 60 / 60 | 0 | 0 | 0 | 0 |
| Native header refusal files | exact streams and exit | 40 / 40 | 0 | 0 | 0 | 0 |
| Native header refusal commands | exact streams and exit | 40 / 40 | 0 | 0 | 0 | 0 |
| VM unclosed headers | classifications and diagnostics against native | 274 / 274 | 0 | 0 | 0 | 0 |
| Native [alias retries](findings/m1-12-commas.md) | AST-only exceptions | 139 / 139 | 0 | 0 | 0 | 0 |
| Native alias retry compile | ordinary exceptions | 119 / 119 | 0 | 0 | 0 | 0 |
| Native alias retry neighbors | valid trees and tokens | 54 / 54 | 0 | 0 | 0 | 0 |
| Native alias retry files | atomic refusals | 50 / 50 | 0 | 0 | 0 | 0 |
| Native alias retry commands | atomic refusals | 50 / 50 | 0 | 0 | 0 | 0 |
| VM alias retries | classifications and diagnostics against native | 362 / 362 | 0 | 0 | 0 | 0 |
| Native [contextual commas](findings/m1-12-commas.md) | AST-only exceptions | 148 / 148 | 0 | 0 | 0 | 0 |
| Native contextual commas compile | ordinary exceptions | 118 / 118 | 0 | 0 | 0 | 0 |
| Native comma neighbors | valid trees and tokens | 96 / 96 | 0 | 0 | 0 | 0 |
| Native contextual comma files | atomic refusals | 46 / 46 | 0 | 0 | 0 | 0 |
| Native contextual comma commands | atomic refusals | 46 / 46 | 0 | 0 | 0 | 0 |
| VM contextual commas | classifications and diagnostics against native | 440 / 440 | 0 | 0 | 0 | 0 |
| Native [f-string braces](findings/m1-12-braces.md) | AST-only exceptions | 95 / 95 | 0 | 0 | 0 | 0 |
| Native f-string braces | ordinary compile exceptions | 77 / 77 | 0 | 0 | 0 | 0 |
| VM f-string braces | classification, flags and diagnostic bytes against native | 256 / 256 | 0 | 0 | 0 | 0 |
| Native malformed prefixes | AST-only exceptions | 144 / 144 | 0 | 0 | 0 | 0 |
| Native malformed prefix compile | ordinary compile exceptions | 144 / 144 | 0 | 0 | 0 | 0 |
| VM malformed prefixes | classification and diagnostics against native | 288 / 288 | 0 | 0 | 0 | 0 |
| Native [root precedence](findings/m1-12-roots.md) | AST-only exceptions | 286 / 286 | 0 | 0 | 0 | 0 |
| Native root precedence compile | ordinary exceptions | 163 / 163 | 0 | 0 | 0 | 0 |
| Native root neighbors | valid AST and tokens | 20 / 20 | 0 | 0 | 0 | 0 |
| Native root precedence files | atomic refusals | 44 / 44 | 0 | 0 | 0 | 0 |
| VM root precedence | classifications and diagnostics against native | 485 / 485 | 0 | 0 | 0 | 0 |
| Native [delimiter retry](findings/m1-12-delimiters.md) | AST-only exceptions | 176 / 176 | 0 | 0 | 0 | 0 |
| Native delimiter retry compile | ordinary exceptions | 166 / 166 | 0 | 0 | 0 | 0 |
| Native balanced delimiters | valid AST and tokens | 12 / 12 | 0 | 0 | 0 | 0 |
| Native delimiter retry files | atomic refusals | 146 / 146 | 0 | 0 | 0 | 0 |
| VM delimiter retry | classifications and diagnostics against native | 363 / 363 | 0 | 0 | 0 | 0 |
| Native [missing suite indentation](findings/m1-12-indent.md) | AST-only exceptions | 240 / 240 | 0 | 0 | 0 | 0 |
| Native suite indentation compile | ordinary exceptions | 240 / 240 | 0 | 0 | 0 | 0 |
| Native indented suite neighbors | valid AST and tokens | 16 / 16 | 0 | 0 | 0 | 0 |
| Native suite indentation files | atomic refusals | 220 / 220 | 0 | 0 | 0 | 0 |
| Native suite indentation commands | representable refusals | 4 / 4 | 0 | 0 | 0 | 0 |
| VM suite indentation | classifications and diagnostics against native | 512 / 512 | 0 | 0 | 0 | 0 |
| Native [competing closers](findings/m1-12-brackets.md) | AST-only exceptions | 277 / 277 | 0 | 0 | 0 | 0 |
| Native competing closer compile | ordinary exceptions | 268 / 268 | 0 | 0 | 0 | 0 |
| Native closing bracket neighbors | valid AST and tokens | 12 / 12 | 0 | 0 | 0 | 0 |
| Native competing closer files | atomic refusals | 250 / 250 | 0 | 0 | 0 | 0 |
| VM competing closers | classifications and diagnostics against native | 566 / 566 | 0 | 0 | 0 | 0 |
| Native [escape ranges](findings/m1-12-escapes.md) | AST-only exceptions | 132 / 132 | 0 | 0 | 0 | 0 |
| Native escape range compile | ordinary exceptions | 129 / 129 | 0 | 0 | 0 | 0 |
| Native escape range neighbors | valid AST and tokens | 12 / 12 | 0 | 0 | 0 | 0 |
| Native file escape ranges | atomic refusals | 123 / 123 | 0 | 0 | 0 | 0 |
| VM escape ranges | classifications and diagnostics against native | 285 / 285 | 0 | 0 | 0 | 0 |
| Native [encoded literals](findings/m1-12-encoded.md) | AST-only exceptions | 168 / 168 | 0 | 0 | 0 | 0 |
| Native encoded literal compile | ordinary exceptions | 168 / 168 | 0 | 0 | 0 | 0 |
| VM encoded literals | classification and diagnostics against native | 372 / 372 | 0 | 0 | 0 | 0 |
| Encoded source files | malformed literal refusal | 168 / 168 | 0 | 0 | 0 | 0 |
| Encoded arithmetic files | status, stdout and stderr | 12 / 12 | 0 | 0 | 0 | 0 |
| Native [recovery](findings/m1-12-recovery.md) | AST-only refusals, four modes | 88 / 88 | 0 | 0 | 0 | 0 |
| Native recovery | compile refusals, three modes | 68 / 68 | 0 | 0 | 0 | 0 |
| VM recovery | classification, flags and diagnostic bytes against native | 184 / 184 | 0 | 0 | 0 | 0 |
| Native authored qualification | AST-only trees on parsed inputs | 87 / 87 | 0 | 0 | 0 | 0 |
| Native qualification tokens | public records for accepted inputs | 50 / 51 | 0 | 0 | 1 | 0 |
| Native qualification syntax | AST-only exceptions | 283 / 283 | 0 | 0 | 0 | 0 |
| Native qualification compile | ordinary exceptions | 295 / 295 | 0 | 0 | 0 | 0 |
| File qualification | selected authored diagnostics and eight inert files | 259 / 259 | 0 | 0 | 0 | 0 |
| Command qualification | eligible authored diagnostics | 120 / 120 | 0 | 0 | 0 | 0 |
| Native qualification depth | acceptance only, two stack sizes and two flags | 84 / 84 | 0 | 0 | 0 | 0 |
| Native and VM [nested AST](findings/m1-12-nesting.md) | whole trees per engine including 257 steps, five malformed controls separate | 28 / 33 | 0 | 0 | 5 | 0 |
| Native and VM nested dictionary keys | valid full trees per engine, ten malformed cases separate | 30 / 40 | 0 | 0 | 10 | 0 |
| Native nested keyword diagnostics | two masks per budget | 20 / 20 | 0 | 0 | 0 | 0 |
| Native nested keyword CLI | complete outcomes per lane per budget | 10 / 10 | 0 | 0 | 0 | 0 |
| Native nested malformed controls | five errors under two masks per budget | 10 / 10 | 0 | 0 | 0 | 0 |
| Native and VM reduced diagnostics | two masks per distinct reduction | 192 / 192 | 0 | 0 | 0 | 0 |
| Native and VM definition indentation | exec per engine and mask | 50 / 50 | 0 | 0 | 0 | 0 |
| File and command definition indentation | complete outcomes per lane | 50 / 50 | 0 | 0 | 0 | 0 |
| Native and VM leading comma | exec per engine and mask | 40 / 40 | 0 | 0 | 0 | 0 |
| File and command leading comma | complete outcomes per lane | 40 / 40 | 0 | 0 | 0 | 0 |
| Native [full frontend on M0 inputs](findings/m1-exit.md) | 135 trees and eight exact syntax refusals | 143 / 143 | 0 | 0 | 0 | 0 |
| Native and VM earlier syntax refusals | eval 176, simple 104, compound 111, definitions 83, imports 92, patterns 106 | 672 / 672 | 0 | 0 | 0 | 0 |
| Native and VM foundation controls | 18 numeric fields and eight NUL cases | 26 / 26 | 0 | 0 | 0 | 0 |
| Native and VM optional type parameter lists | bounded type defaults and legal neighbors under two masks | 256 / 256 | 0 | 0 | 0 | 0 |
| Native and VM configured mode results | classifications, flags and errors per engine | 1938 / 1938 | 0 | 0 | 0 | 0 |
| Native and VM selector projections | wrapper argument exceptions | 2 / 2 | 0 | 0 | 0 | 0 |
| Native and VM extended options | additional requests, boundaries and settings | 727 / 727 | 0 | 0 | 0 | 0 |
| Native and VM warning events | two masks and six filters per engine | 1416 / 1416 | 0 | 0 | 0 | 0 |
| VM field scanner rejections | strict scanner only | 12 / 12 | 0 | 0 | 0 | 0 |
| Native [upstream modules](findings/m1-12-upstream.md) | Lib/test isolated AST comparison | 1052 / 1052 | 0 | 0 | 0 | 0 |
| Native upstream module compile | 1,035 successes, eight context failures, nine syntax errors | 1052 / 1052 | 0 | 0 | 0 | 0 |
| Native upstream static fixtures | distinct raw inputs in their original modes | 1204 / 1204 | 0 | 0 | 0 | 0 |
| Native eval neighbors | trimmed copies of upstream eval inputs | 77 / 77 | 0 | 0 | 0 | 0 |
| Native and VM [codec selection](findings/m1-codecs.md) | 422 text labels and 24 nontext or unavailable | 446 / 446 | 0 | 0 | 0 | 0 |
| Single-byte table checks | 60 tables, 292 unassigned cells | 15360 / 15360 | 0 | 0 | 0 | 0 |
| East Asian table checks | 14 stateless codecs including holes | 374156 / 374156 | 0 | 0 | 0 | 0 |
| GB18030 pointer checks | four-byte inputs including gaps | 1587600 / 1587600 | 0 | 0 | 0 | 0 |
| Native and VM single-byte source requests | aliases, maps, BOM and holes | 842 / 842 | 0 | 0 | 0 | 0 |
| Native and VM CJK source requests | 114 byte sources under two masks | 228 / 228 | 0 | 0 | 0 | 0 |
| Native and VM shift and terminal requests | HZ, ISO-2022 and malformed UTF-8 | 257 / 257 | 0 | 0 | 0 | 0 |
| Native and VM special source requests | 369 rows, including mode controls | 657 / 657 | 0 | 0 | 0 | 0 |
| Native and VM special source boundaries | 307 rows under two masks | 614 / 614 | 0 | 0 | 0 | 0 |
| Native special source files | 128 originals and 42 decoded faults | 170 / 170 | 0 | 0 | 0 | 0 |
| Native and VM tokenizer exceptions | 169 exception occurrences and 233 successful controls | 402 / 402 | 0 | 0 | 0 | 0 |
| Native and VM tokenizer follow-up | 60 exceptions and 17 streams | 77 / 77 | 0 | 0 | 0 | 0 |
| Native and VM tokenizer EOF | retained continuation buffer positions | 48 / 48 | 0 | 0 | 0 | 0 |
| Native and VM malformed joins | misplaced continuation characters | 24 / 24 | 0 | 0 | 0 | 0 |
| Native mixed unary depth | 120 previous paths and 60 compositions per stack budget | 180 / 180 | 0 | 0 | 0 | 0 |
| Native and VM list adjacency | 70 inputs under two masks | 140 / 140 | 0 | 0 | 0 | 0 |
| Native list adjacency CLI | file and command diagnostics | 120 / 120 | 0 | 0 | 0 | 0 |
| Native independent source challenge | 92 modules and 92 deletions per compiler lane | 184 / 184 | 0 | 0 | 0 | 0 |
| Native handler and margin inputs | 120 mode cases plus 90 nested controls | 210 / 210 | 0 | 0 | 0 | 0 |
| Native handler text | decoded interactive input | 60 / 60 | 0 | 0 | 0 | 0 |
| VM handler and margin inputs | 210 byte inputs under two masks | 420 / 420 | 0 | 0 | 0 | 0 |
| Native unary depth | direct and grouped prefixes, per stack budget | 90 / 90 | 0 | 0 | 0 | 0 |
| Native nested display depth | 62 resource, 126 legal, 104 syntax per stack budget | 292 / 292 | 0 | 0 | 0 | 0 |
| General syntax and diagnostics | partial, bounded expressions and statements | unknown | unknown | unknown | unknown | unknown |
| Object model, imports and stdlib | unimplemented | unknown | unknown | unknown | unknown | unknown |
| C ABI and platform matrix | unqualified | unknown | unknown | unknown | unknown | unknown |
| Native [flat addition chains](findings/m1-12-flat.md) | three lengths in command and file modes | 6 / 6 | 0 | 0 | 0 | 0 |

The [exit audit](findings/m1-exit.md) separates full frontend results
from restricted M0 parser and execution rows. Historical tree-only rows
exclude invalid sources. The new diagnostic rows compare their exception
fields separately and retain every original case. The wrapper row records
the original Python-only test. The selector projections compare Blood
results on both engines without claiming runtime objects.

The [independent qualification](findings/m1-12-qualification.md) records
40 held-out originals and 40 single-byte deletions, including six legal
edits. Both native compiler lanes matched all 80 observations after two
repairs. Keep those results separate from installed inputs and authored
regressions. Full frontend parity and dedicated-host performance remain open.
See the [M1 startup and memory follow-up](findings/m1-resident-data.md) for measured changes and unchanged runtime refusals.
See the [tail investigation](findings/m1-tail-audit.md) for the historical RSS repeat and dedicated-host work still open.

The [qualification rows](findings/m1-12.md) count distinct inputs to each
interface. Use bytes for public tokens, mode and bytes within each fixed
compiler lane, and include stack and flag settings for depth. Path counts,
repeat runs, independent review and cross-suite overlaps are separate.
The [frozen diagnostics replay](findings/m1-12-frozen-diagnostics.md)
covers all 475 distinct invalid edits and all 96 distinct reduction results.
The eight successful try/pass files now match on the file execution path.
The [adverse diagnostic replay](findings/m1-12-adverse-diagnostics.md)
tracks earlier studies outside the frozen corpus separately. The
[extended diagnostic comparison](findings/m1-12-zero-diagnostics.md)
matched every available result in the recorded studies, including
2,967 independent API observations and 120 independent NUL files.
Oracle memory failures remain uncredited. The [valid-input replay](findings/m1-12-valid-inputs.md)
restores three nested keys, with 57/57 valid trees and 357/357 invalid
cases at each stack budget. General diagnostic parity remains unproven.

The 115 cases are shared across two execution paths. Count them once per path. The original two authored tests include local limit and unsupported-input checks. They do not prove error compatibility. For example, `x = 1` is valid Python with a statement AST, still unsupported by the evaluator. The legacy API retains its integer and depth limits. See [M2](findings/m2-execution.md) for CLI promotions and resource guards. These examples lie outside the positive inventory.

The AST inventory lists 111 concrete classes. The seven hand-built samples and the production parser comparisons are separate native lanes. VM tests exercise the arena and parser without structured JSON comparison. Parser inventories overlap M0. The eight invalid print cases match both CLI lanes. The AST-only adapter still returns a generic refusal for those cases. F-string scanning does not establish AST or execution support.

Compilation can now consume malformed UTF-8 confined to scanner-confirmed comments under direct UTF-8. All 48 source maps match. The byte-token inventories retain two original and one authored reference exceptions separately from successful streams. The restricted evaluator accepts pass-only modules and inert top-level try suites with empty output. The M2 CLI also accepts mixed pass and print modules. The diagnostic order inventory overlaps other suites.

## Planned Blood module coverage

[Port candidates](plans/m5.md) are unqualified. No module matches are
credited. Track shared byte, Unicode and numeric primitives separately
from struct/_struct, json/_json, itertools, collections/_collections and
re/_sre. Denominators remain unknown until each inventory is frozen.
For each public and private entry point record generic, forced Blood and
automatic results separately, including observed dispatch, fallbacks,
callback order, types and errors. Count unsupported paths explicitly.

## Frontend reference checks

[M1-01](findings/m1-01.md) checks the [frozen oracle](../tests/frontend/README.md) against isolated CPython. AST and compile each reproduce 11/11 observations. Public tokens reproduce 9/11 with two explicit skips for rejected programs. No Coral adapter was tested. These observations contribute zero Coral matches.

## Accounting contract

- Inventory features separately from test inputs. Freeze a versioned manifest per area with stable IDs, upstream source, entry point, platform, modes and expected observation. Reconcile against upstream lists at each pin change. Include omitted items as untested until triaged.
- Count each ID once per inventory. **Matched** agrees on every promised observation, including expected rejection. **Different** includes wrong acceptance, unexpected refusal, crashes, timeouts or output drift. **Unsupported** marks known missing valid behavior. **Skipped** requires a named reason for a planned omission. **Untested** has no usable result. Broken oracles invalidate runs. Never reclassify regressions to improve a score.
- Total = matched + different + unsupported + skipped + untested. Report executions separately. Unknown is never zero. A 100% claim needs independently reviewed inventory completeness and every item matched across the stated matrix. No finite suite alone proves equivalence for all programs.
- In the same change as behavior, update the ledger with implementation, fixtures, [findings](templates.md) and [performance evidence](plans/performance.md). Split into linked area tables as needed. Record counterexamples even if a benchmark improves.

## Flat-chain runtime follow-up

[Caller-specific classifications](findings/m1-12-flat.md#caller-context-and-independent-review-of-cd404c9)
per stack budget reached 252/252 fresh, 168/252 repeated (84 gains and
84 losses), and 168/252 via C callbacks. Track the separate warmed
losses of 83 accepts and one syntax classification per budget until
runtime caller and thread recursion state are available.
