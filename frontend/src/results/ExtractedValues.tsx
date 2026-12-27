import { Accordion, ScrollArea, Table } from '@mantine/core'
import type { ExtractedValue } from '../check/checkResult'

type ExtractedValuesProps = {
  values: ExtractedValue[]
}

export function ExtractedValues({ values }: ExtractedValuesProps) {
  return (
    <Accordion order={3}>
      <Accordion.Item value="extracted-values">
        <Accordion.Control>Asiakirjoista poimitut tiedot ({values.length})</Accordion.Control>
        <Accordion.Panel>
          <ScrollArea.Autosize mah={320} type="auto" viewportProps={{ tabIndex: 0 }}>
            <Table stickyHeader miw={600}>
              <Table.Thead>
                <Table.Tr>
                  <Table.Th>Tieto</Table.Th>
                  <Table.Th>Arvo</Table.Th>
                  <Table.Th>Tiedosto</Table.Th>
                  <Table.Th>Vaatimus</Table.Th>
                </Table.Tr>
              </Table.Thead>
              <Table.Tbody>
                {values.map(({ file, field, value, requirement }) => (
                  <Table.Tr key={`${file} ${field}`}>
                    <Table.Td>{field}</Table.Td>
                    <Table.Td>{value}</Table.Td>
                    <Table.Td>{file}</Table.Td>
                    <Table.Td>{requirement}</Table.Td>
                  </Table.Tr>
                ))}
              </Table.Tbody>
            </Table>
          </ScrollArea.Autosize>
        </Accordion.Panel>
      </Accordion.Item>
    </Accordion>
  )
}
