import { Textarea, Text } from "@chakra-ui/react"

interface FreeFormInputProps {
  value: string
  onChange: (value: string) => void
  label?: string
  placeholder?: string
  maxLength?: number
}

export function FreeFormInput({ 
  value, 
  onChange, 
  label, 
  placeholder = "Please share your thoughts...",
  maxLength = 5000 
}: FreeFormInputProps) {
  return (
    <div>
      {label && <Text mb={2}>{label}</Text>}
      <Textarea
        value={value}
        onChange={(e) => onChange(e.target.value)}
        placeholder={placeholder}
        maxLength={maxLength}
        rows={4}
      />
      <Text fontSize="xs" color="gray.500" mt={1} textAlign="right">
        {value.length}/{maxLength}
      </Text>
    </div>
  )
}