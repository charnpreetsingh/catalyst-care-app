import { Box, Stack, Text } from "@chakra-ui/react"
import { useState, useEffect } from "react"
import { Button } from "@/components/ui/button"
import { RatingInput } from "./RatingInput"
import { YesNoInput } from "./YesNoInput"
import { FreeFormInput } from "./FreeFormInput"
import type { QuestionPublic } from "@/client"

interface FeedbackQuestionFormProps {
  question: QuestionPublic & { question_type?: { name: string } }
  onSubmit: (value: any) => void
  isSubmitting?: boolean
}

export function FeedbackQuestionForm({ 
  question, 
  onSubmit, 
  isSubmitting = false 
}: FeedbackQuestionFormProps) {
  const [value, setValue] = useState<any>(null)

  // Reset value when question changes
  useEffect(() => {
    setValue(null)
  }, [question.id])

  const handleSubmit = () => {
    if (value !== null && value !== "") {
      onSubmit(value)
    }
  }

  const renderInput = () => {
    const questionType = question.question_type?.name?.toLowerCase()
    
    switch (questionType) {
      case "rating":
        return (
          <RatingInput
            value={value || 0}
            onChange={setValue}
          />
        )
      case "yes_no":
        return (
          <YesNoInput
            value={value}
            onChange={setValue}
          />
        )
      case "free_form":
      case "templated":
        return (
          <FreeFormInput
            value={value || ""}
            onChange={setValue}
            placeholder={question.detail || undefined}
          />
        )
      default:
        return <Text color="red.500">Unknown question type</Text>
    }
  }

  const isValid = () => {
    const questionType = question.question_type?.name?.toLowerCase()
    switch (questionType) {
      case "rating":
        return value >= 1 && value <= 10
      case "yes_no":
        return value !== null
      case "free_form":
      case "templated":
        return value && typeof value === 'string' && value.trim().length > 0
      default:
        return false
    }
  }

  return (
    <Box p={6} borderWidth={1} borderRadius="md" borderColor="gray.200">
      <Stack gap={4}>
        <Box>
          <Text fontSize="lg" fontWeight="semibold" mb={1}>
            {question.name}
          </Text>
          {question.detail && (
            <Text fontSize="sm" color="gray.600">
              {question.detail}
            </Text>
          )}
        </Box>
        
        <Box>{renderInput()}</Box>
        
        <Button
          onClick={handleSubmit}
          disabled={!isValid() || isSubmitting}
          loading={isSubmitting}
          colorScheme="blue"
          alignSelf="flex-start"
        >
          Submit Response
        </Button>
      </Stack>
    </Box>
  )
}