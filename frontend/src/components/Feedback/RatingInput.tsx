import { HStack, IconButton, Text } from "@chakra-ui/react"
import { FiStar } from "react-icons/fi"

interface RatingInputProps {
  value: number
  onChange: (value: number) => void
  label?: string
}

export function RatingInput({ value, onChange, label }: RatingInputProps) {
  return (
    <div>
      {label && <Text mb={2}>{label}</Text>}
      <HStack gap={1}>
        {[1, 2, 3, 4, 5, 6, 7, 8, 9, 10].map((rating) => (
          <IconButton
            key={rating}
            aria-label={`Rate ${rating}`}
            variant={value >= rating ? "solid" : "outline"}
            colorScheme={value >= rating ? "blue" : "gray"}
            size="sm"
            onClick={() => onChange(rating)}
          >
            {rating}
          </IconButton>
        ))}
      </HStack>
      <Text fontSize="sm" color="gray.600" mt={1}>
        Rate from 1 (worst) to 10 (best)
      </Text>
    </div>
  )
}