import { Button, HStack, Text } from "@chakra-ui/react"

interface YesNoInputProps {
  value: boolean | null
  onChange: (value: boolean) => void
  label?: string
}

export function YesNoInput({ value, onChange, label }: YesNoInputProps) {
  return (
    <div>
      {label && <Text mb={2}>{label}</Text>}
      <HStack gap={4}>
        <Button
          variant={value === true ? "solid" : "outline"}
          colorScheme={value === true ? "green" : "gray"}
          onClick={() => onChange(true)}
          size="md"
          width="100px"
        >
          Yes
        </Button>
        <Button
          variant={value === false ? "solid" : "outline"}
          colorScheme={value === false ? "red" : "gray"}
          onClick={() => onChange(false)}
          size="md"
          width="100px"
        >
          No
        </Button>
      </HStack>
    </div>
  )
}