# Geist Wider

Geist Wider is based on [Geist Sans](https://github.com/vercel/geist-font) 1.900 by Vercel and Basement Studio.

## Differences from Geist Sans

Cyrillic ь, ъ and њ are kerned on their right side, and the stem of ы sits further from the bowl.

![ьт ья ьч ъя мы set in Geist Sans and in Geist Wider](./documentation/geist-wider/kerning.png)

Latin and Cyrillic letters are 3% wider: both the shapes and the spacing. Digits, punctuation and symbols keep their width.

![Two lines of English text set before and after the widening](./documentation/geist-wider/width-en.png)

![Two lines of Russian text set before and after the widening](./documentation/geist-wider/width-ru.png)

The a without a tail (`ss01`), round dots (`ss08`) and alternate 0 and 1 (`ss09`) are the default shapes. The same features bring back the original ones.

![A quaint jiffy at 10:01! set with the original and the new default shapes](./documentation/geist-wider/sets.png)

## Installation

Download `GeistWider-1.0.0.zip` from the [Geist Wider release](https://github.com/sugrarin/geist-font/releases/latest). It holds static OTF and TTF files for desktop apps, variable TTF files, and WOFF2 files for the web.

```css
@font-face {
  font-family: "Geist Wider";
  src: url("GeistWider[wght].woff2") format("woff2");
  font-weight: 100 900;
  font-style: normal;
}

@font-face {
  font-family: "Geist Wider";
  src: url("GeistWider-Italic[wght].woff2") format("woff2");
  font-weight: 100 900;
  font-style: italic;
}
```

## License

Geist Wider is a modified version of Geist and is licensed under the [SIL Open Font License, Version 1.1](./OFL.txt).
