import { createTheme } from '@mantine/core'

const fontFamily = "'Source Sans 3 Variable', sans-serif"

export const theme = createTheme({
  colors: {
    green: [
      '#eef7ed', '#dcecdb', '#b7d8b5', '#8ec38c', '#6cb169',
      '#56a553', '#32912e', '#2a7a27', '#22641f', '#184a16',
    ],
  },
  primaryColor: 'green',
  primaryShade: 7,
  defaultRadius: 'xs',
  fontFamily,
  headings: { fontFamily },
})
