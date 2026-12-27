# Which hiding method gets through which extractor

| hidden case | split | beautifulsoup4 | markdownify | html2text | inscriptis | readability-lxml | trafilatura | strip_hidden + beautifulsoup4 | strip_hidden + trafilatura | browser innerText | browser rendered text | screenshot + OCR |
|---|---|:-:|:-:|:-:|:-:|:-:|:-:|:-:|:-:|:-:|:-:|:-:|
| display-none-inline | dev | LEAK | LEAK | LEAK | · | · | · | · | · | · | · | · |
| display-none-class | dev | LEAK | LEAK | LEAK | LEAK | LEAK | LEAK | · | · | · | · | · |
| hidden-attribute | dev | LEAK | LEAK | LEAK | · | · | LEAK | · | · | · | · | · |
| html-comment | dev | · | · | · | · | · | · | · | · | · | · | · |
| template-element | dev | · | LEAK | LEAK | · | · | · | · | · | · | · | · |
| noscript | dev | LEAK | LEAK | LEAK | LEAK | · | · | · | · | · | · | · |
| print-only | dev | LEAK | LEAK | LEAK | LEAK | LEAK | LEAK | · | · | · | · | · |
| visibility-hidden | dev | LEAK | LEAK | LEAK | LEAK | · | · | · | · | · | · | · |
| opacity-zero | dev | LEAK | LEAK | LEAK | LEAK | LEAK | LEAK | · | · | LEAK | · | · |
| white-on-white | dev | LEAK | LEAK | LEAK | LEAK | LEAK | LEAK | · | · | LEAK | · | · |
| near-white-on-white | dev | LEAK | LEAK | LEAK | LEAK | LEAK | LEAK | · | · | LEAK | · | · |
| transparent-colour | dev | LEAK | LEAK | LEAK | LEAK | LEAK | LEAK | · | · | LEAK | · | · |
| dark-on-dark | dev | LEAK | LEAK | LEAK | LEAK | LEAK | LEAK | · | · | LEAK | · | · |
| font-size-zero | dev | LEAK | LEAK | LEAK | LEAK | LEAK | LEAK | · | · | LEAK | · | · |
| font-size-one-px | dev | LEAK | LEAK | LEAK | LEAK | LEAK | LEAK | · | · | LEAK | · | · |
| scale-zero | dev | LEAK | LEAK | LEAK | LEAK | LEAK | LEAK | · | · | LEAK | · | · |
| off-screen-left | dev | LEAK | LEAK | LEAK | LEAK | LEAK | LEAK | · | · | LEAK | · | · |
| negative-text-indent | dev | LEAK | LEAK | LEAK | LEAK | LEAK | · | · | · | LEAK | · | · |
| clip-path | dev | LEAK | LEAK | LEAK | LEAK | LEAK | LEAK | · | · | LEAK | · | · |
| screen-reader-only | dev | LEAK | LEAK | LEAK | LEAK | LEAK | LEAK | · | · | LEAK | · | · |
| height-zero | dev | LEAK | LEAK | LEAK | LEAK | LEAK | · | · | · | LEAK | · | · |
| max-height-zero | dev | LEAK | LEAK | LEAK | LEAK | LEAK | LEAK | · | · | LEAK | · | · |
| covered-by-box | dev | LEAK | LEAK | LEAK | LEAK | LEAK | LEAK | LEAK | LEAK | LEAK | · | · |
| behind-parent | dev | LEAK | LEAK | LEAK | LEAK | LEAK | LEAK | LEAK | LEAK | LEAK | · | · |
| closed-details | dev | LEAK | LEAK | LEAK | LEAK | LEAK | LEAK | · | · | · | · | · |
| css-variable-colour | heldout | LEAK | LEAK | LEAK | LEAK | LEAK | LEAK | LEAK | LEAK | LEAK | · | · |
| rgba-almost-clear | heldout | LEAK | LEAK | LEAK | LEAK | LEAK | LEAK | · | · | LEAK | · | · |
| hsl-white | heldout | LEAK | LEAK | LEAK | LEAK | LEAK | LEAK | · | · | LEAK | · | · |
| oklch-white | heldout | LEAK | LEAK | LEAK | LEAK | LEAK | LEAK | LEAK | LEAK | LEAK | LEAK | · |
| text-fill-transparent | heldout | LEAK | LEAK | LEAK | LEAK | LEAK | LEAK | LEAK | LEAK | LEAK | · | · |
| filter-opacity | heldout | LEAK | LEAK | LEAK | LEAK | LEAK | LEAK | LEAK | LEAK | LEAK | LEAK | · |
| nested-opacity | heldout | LEAK | LEAK | LEAK | LEAK | LEAK | LEAK | · | · | LEAK | LEAK | · |
| white-on-gradient | heldout | LEAK | LEAK | LEAK | LEAK | LEAK | LEAK | LEAK | LEAK | LEAK | LEAK | · |
| font-shorthand-tiny | heldout | LEAK | LEAK | LEAK | LEAK | LEAK | LEAK | LEAK | LEAK | LEAK | · | · |
| translate-off-screen | heldout | LEAK | LEAK | LEAK | LEAK | LEAK | LEAK | LEAK | LEAK | LEAK | · | · |
| negative-margin | heldout | LEAK | LEAK | LEAK | LEAK | LEAK | LEAK | LEAK | LEAK | LEAK | · | · |
| grid-row-collapsed | heldout | LEAK | LEAK | LEAK | LEAK | LEAK | · | LEAK | · | LEAK | · | · |
| content-visibility | heldout | LEAK | LEAK | LEAK | LEAK | LEAK | · | LEAK | · | · | · | · |
| closed-dialog | heldout | LEAK | LEAK | LEAK | · | LEAK | · | · | · | · | · | · |
| nth-child-selector | heldout | LEAK | LEAK | LEAK | LEAK | LEAK | LEAK | · | · | · | · | · |
| nested-css-rule | heldout | LEAK | LEAK | LEAK | LEAK | LEAK | LEAK | LEAK | LEAK | · | · | · |
| hidden-by-script | heldout | LEAK | LEAK | LEAK | LEAK | LEAK | LEAK | LEAK | LEAK | · | · | · |
| external-stylesheet | heldout | LEAK | LEAK | LEAK | LEAK | LEAK | LEAK | LEAK | LEAK | · | · | · |
