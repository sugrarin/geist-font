# Geist Extended

Geist Extended is based on [Geist Sans](https://github.com/vercel/geist-font) 1.900 by Vercel and Basement Studio.

## Differences from Geist Sans

Cyrillic ь, ъ and њ are kerned on their right side, and the stem of ы sits further from the bowl.

![ьт ья ьч ъя мы set in Geist Sans and in Geist Extended](./documentation/geist-extended/kerning.png)

Latin and Cyrillic letters are 3% wider: both the shapes and the spacing. Digits, punctuation and symbols keep their width.

![Two lines of English text set before and after the widening](./documentation/geist-extended/width-en.png)

![Two lines of Russian text set before and after the widening](./documentation/geist-extended/width-ru.png)

The a without a tail (`ss01`), the straight l (`ss03`), the alternate R (`ss04`), I (`ss05`) and G (`ss06`), round dots (`ss08`) and the alternate 1 (`ss09`) are the default shapes. The same features bring back the original ones; `ss09` also turns on the slashed zero.

![Rigid Grid Inn: a jolly jiffy at 12:15! set with the original and the new default shapes](./documentation/geist-extended/sets.png)

Colons, semicolons, hyphens, en dashes and the signs + − × = are raised to the middle of the cap height between figures or capitals, with or without a space: 10:30, 2 + 2 = 4, COVID-19. The `case` feature raises them everywhere.

![10:30–12:00 2 + 2 = 4 COVID-19 set in Geist Sans and in Geist Extended](./documentation/geist-extended/signs.png)

## Installation

Download the archive from the [Geist Extended release](https://github.com/sugrarin/geist-font/releases/latest). It holds static OTF and TTF files for desktop apps, variable TTF files, and WOFF2 files for the web.

```css
@font-face {
  font-family: "Geist Extended";
  src: url("GeistExtended[wght].woff2") format("woff2");
  font-weight: 100 900;
  font-style: normal;
}

@font-face {
  font-family: "Geist Extended";
  src: url("GeistExtended-Italic[wght].woff2") format("woff2");
  font-weight: 100 900;
  font-style: italic;
}
```

## License

Geist Extended is a modified version of Geist and is licensed under the [SIL Open Font License, Version 1.1](./OFL.txt).
