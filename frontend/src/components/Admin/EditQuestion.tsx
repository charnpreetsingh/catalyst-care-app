import { useMutation, useQuery, useQueryClient } from "@tanstack/react-query"
import { type SubmitHandler, useForm } from "react-hook-form"

import { type QuestionUpdate, type QuestionPublic, SurveysService } from "@/client"
import type { ApiError } from "@/client/core/ApiError"
import useCustomToast from "@/hooks/useCustomToast"
import { handleError } from "@/utils"
import {
  Button,
  DialogActionTrigger,
  DialogTitle,
  Input,
  Text,
  VStack,
  Textarea,
  IconButton,
} from "@chakra-ui/react"
import { useEffect } from "react"
import { FiEdit2 } from "react-icons/fi"
import {
  DialogBody,
  DialogCloseTrigger,
  DialogContent,
  DialogFooter,
  DialogHeader,
  DialogRoot,
  DialogTrigger,
} from "../ui/dialog"
import { Field } from "../ui/field"

interface EditQuestionProps {
  question: QuestionPublic
  campaignId: string
}

const EditQuestion = ({ question, campaignId }: EditQuestionProps) => {
  const queryClient = useQueryClient()
  const { showSuccessToast } = useCustomToast()
  
  // Fetch question types
  const { data: questionTypes, isLoading: isLoadingQuestionTypes } = useQuery({
    queryKey: ["questionTypes"],
    queryFn: async () => {
      const apiUrl = import.meta.env.VITE_API_URL || "";
      const response = await fetch(`${apiUrl}/api/v1/surveys/question-types/`, {
        headers: {
          Authorization: `Bearer ${localStorage.getItem("access_token")}`,
        },
      });
      if (!response.ok) throw new Error("Failed to fetch question types");
      return response.json();
    },
  })

  const {
    register,
    handleSubmit,
    reset,
    formState: { errors, isValid, isSubmitting },
  } = useForm<QuestionUpdate>({
    mode: "onBlur",
    criteriaMode: "all",
    defaultValues: {
      name: question.name,
      detail: question.detail || "",
      question_type_id: question.question_type_id,
    },
  })

  useEffect(() => {
    reset({
      name: question.name,
      detail: question.detail || "",
      question_type_id: question.question_type_id,
    })
  }, [question, reset])

  const mutation = useMutation({
    mutationFn: (data: QuestionUpdate) =>
      SurveysService.updateQuestion({ 
        questionId: question.id,
        requestBody: data 
      }),
    onSuccess: () => {
      showSuccessToast("Question updated successfully.")
      queryClient.invalidateQueries({ queryKey: ["campaignQuestions", campaignId] })
    },
    onError: (err: ApiError) => {
      handleError(err)
    },
  })

  const onSubmit: SubmitHandler<QuestionUpdate> = (data) => {
    mutation.mutate(data)
  }

  const getQuestionTypeLabel = (typeName: string) => {
    switch (typeName) {
      case "rating":
        return "Rating (1-5 scale)"
      case "yes_no":
        return "Yes/No"
      case "templated":
        return "Templated Response"
      case "free_form":
        return "Free Form Text"
      default:
        return typeName
    }
  }

  return (
    <DialogRoot
      size={{ base: "xs", md: "md" }}
      placement="center"
    >
      <DialogTrigger asChild>
        <IconButton
          aria-label="Edit question"
          variant="ghost"
          size="sm"
        >
          <FiEdit2 />
        </IconButton>
      </DialogTrigger>
      <DialogContent>
        <form onSubmit={handleSubmit(onSubmit)}>
          <DialogHeader>
            <DialogTitle>Edit Question</DialogTitle>
          </DialogHeader>
          <DialogBody>
            <Text mb={4}>
              Update question details.
            </Text>
            <VStack gap={4}>
              <Field
                required
                invalid={!!errors.name}
                errorText={errors.name?.message}
                label="Question Text"
              >
                <Input
                  id="name"
                  {...register("name", {
                    required: "Question text is required",
                    minLength: {
                      value: 3,
                      message: "Question must be at least 3 characters",
                    },
                    maxLength: {
                      value: 255,
                      message: "Question must be less than 255 characters",
                    },
                  })}
                  placeholder="Enter your question"
                  type="text"
                />
              </Field>

              <Field
                invalid={!!errors.detail}
                errorText={errors.detail?.message}
                label="Additional Details (Optional)"
              >
                <Textarea
                  id="detail"
                  {...register("detail", {
                    maxLength: {
                      value: 1000,
                      message: "Details must be less than 1000 characters",
                    },
                  })}
                  placeholder="Provide any additional context or instructions"
                  rows={3}
                />
              </Field>

              <Field
                required
                invalid={!!errors.question_type_id}
                errorText={errors.question_type_id?.message}
                label="Question Type"
              >
                <select
                  {...register("question_type_id", {
                    required: "Question type is required",
                  })}
                  disabled={isLoadingQuestionTypes}
                  style={{
                    width: "100%",
                    padding: "0.5rem",
                    borderRadius: "0.375rem",
                    border: "1px solid #e2e8f0",
                    backgroundColor: "white",
                    fontSize: "1rem",
                  }}
                >
                  <option value="">Select a question type</option>
                  {questionTypes?.map((questionType: any) => (
                    <option key={questionType.id} value={questionType.id}>
                      {getQuestionTypeLabel(questionType.name)}
                    </option>
                  ))}
                </select>
              </Field>
            </VStack>
          </DialogBody>

          <DialogFooter gap={2}>
            <DialogActionTrigger asChild>
              <Button
                variant="subtle"
                colorPalette="gray"
                disabled={isSubmitting}
              >
                Cancel
              </Button>
            </DialogActionTrigger>
            <Button
              variant="solid"
              type="submit"
              disabled={!isValid}
              loading={isSubmitting}
            >
              Update Question
            </Button>
          </DialogFooter>
        </form>
        <DialogCloseTrigger />
      </DialogContent>
    </DialogRoot>
  )
}

export default EditQuestion