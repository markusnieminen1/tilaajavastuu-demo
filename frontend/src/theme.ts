import { Button, createTheme, ScrollArea } from '@mantine/core'
import classes from './marks.module.css'

export const theme = createTheme({
  colors: {
    green: [
      '#eef7ed', '#dcecdb', '#b7d8b5', '#8ec38c', '#6cb169',
      '#56a553', '#32912e', '#2a7a27', '#22641f', '#184a16',
    ],
  },
  primaryColor: 'green',
  primaryShade: 8,
  defaultRadius: 0,
  focusClassName: classes.focus,
  fontFamily: "'Source Sans 3 Variable', sans-serif",
  headings: {
    fontFamily: "'Zilla Slab', serif",
    fontWeight: '600',
    sizes: { h1: { fontSize: '3.25rem', lineHeight: '1.1' }, h2: { fontSize: '2.25rem' } },
  },
  components: {
    Button: Button.extend({ defaultProps: { fw: 600 } }),
    ScrollArea: ScrollArea.extend({ styles: { thumb: { borderRadius: 0 } } }),
  },
})
