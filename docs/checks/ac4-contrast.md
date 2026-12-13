# AC4 - body-text contrast, dark mode (and light mode for comparison)

WCAG 2.2 contrast ratio, threshold **4.5:1** for body text.
Dark values come from `color.text.1-4` on `color.bg.page`, `color.bg.container`,
`color.bg.elevated` and `color.bg.subtle`.

## dark mode

| foreground | background | ratio | threshold | result |
| --- | --- | --- | --- | --- |
| text.1 #F4F6F9 | bg.page #0C0F15 | 17.72 | 4.5 | pass |
| text.1 #F4F6F9 | bg.container #151A22 | 16.13 | 4.5 | pass |
| text.1 #F4F6F9 | bg.elevated #1D232D | 14.58 | 4.5 | pass |
| text.1 #F4F6F9 | bg.subtle #232A35 | 13.34 | 4.5 | pass |
| text.2 #D2D8E1 | bg.page #0C0F15 | 13.38 | 4.5 | pass |
| text.2 #D2D8E1 | bg.container #151A22 | 12.18 | 4.5 | pass |
| text.2 #D2D8E1 | bg.elevated #1D232D | 11.01 | 4.5 | pass |
| text.2 #D2D8E1 | bg.subtle #232A35 | 10.08 | 4.5 | pass |
| text.3 #A6AEBB | bg.page #0C0F15 | 8.58 | 4.5 | pass |
| text.3 #A6AEBB | bg.container #151A22 | 7.81 | 4.5 | pass |
| text.3 #A6AEBB | bg.elevated #1D232D | 7.06 | 4.5 | pass |
| text.3 #A6AEBB | bg.subtle #232A35 | 6.46 | 4.5 | pass |
| text.4 #8F98A6 | bg.page #0C0F15 | 6.59 | 4.5 | pass |
| text.4 #8F98A6 | bg.container #151A22 | 5.99 | 4.5 | pass |
| text.4 #8F98A6 | bg.elevated #1D232D | 5.42 | 4.5 | pass |
| text.4 #8F98A6 | bg.subtle #232A35 | 4.96 | 4.5 | pass |

* additional text pair chart.label on bg.container: 9.33
* additional text pair chart.label on bg.page: 10.25
* additional text pair chart.tooltip.text on chart.tooltip.bg: 13.16
* additional text pair text.1 on bg.elevated: 14.58

* graphic chart.axis on bg.page: 3.30
* graphic chart.axis on bg.container: 3.00
* graphic border.3 on bg.container: 3.79
* graphic border.3 on bg.page: 4.17

## light mode

| foreground | background | ratio | threshold | result |
| --- | --- | --- | --- | --- |
| text.1 #12161D | bg.page #F6F7F9 | 16.91 | 4.5 | pass |
| text.1 #12161D | bg.container #FFFFFF | 18.13 | 4.5 | pass |
| text.1 #12161D | bg.elevated #FFFFFF | 18.13 | 4.5 | pass |
| text.1 #12161D | bg.subtle #EDF0F4 | 15.86 | 4.5 | pass |
| text.2 #333B47 | bg.page #F6F7F9 | 10.55 | 4.5 | pass |
| text.2 #333B47 | bg.container #FFFFFF | 11.31 | 4.5 | pass |
| text.2 #333B47 | bg.elevated #FFFFFF | 11.31 | 4.5 | pass |
| text.2 #333B47 | bg.subtle #EDF0F4 | 9.89 | 4.5 | pass |
| text.3 #556070 | bg.page #F6F7F9 | 5.95 | 4.5 | pass |
| text.3 #556070 | bg.container #FFFFFF | 6.38 | 4.5 | pass |
| text.3 #556070 | bg.elevated #FFFFFF | 6.38 | 4.5 | pass |
| text.3 #556070 | bg.subtle #EDF0F4 | 5.58 | 4.5 | pass |
| text.4 #636C7A | bg.page #F6F7F9 | 4.95 | 4.5 | pass |
| text.4 #636C7A | bg.container #FFFFFF | 5.31 | 4.5 | pass |
| text.4 #636C7A | bg.elevated #FFFFFF | 5.31 | 4.5 | pass |
| text.4 #636C7A | bg.subtle #EDF0F4 | 4.64 | 4.5 | pass |

* additional text pair chart.label on bg.container: 7.56
* additional text pair chart.label on bg.page: 7.05
* additional text pair chart.tooltip.text on chart.tooltip.bg: 14.59
* additional text pair text.1 on bg.elevated: 18.13

* graphic chart.axis on bg.page: 3.05
* graphic chart.axis on bg.container: 3.27
* graphic border.3 on bg.container: 3.24
* graphic border.3 on bg.page: 3.02

