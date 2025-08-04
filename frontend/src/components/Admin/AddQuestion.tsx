import { useMutation, useQuery, useQueryClient } from "@tanstack/react-query"
import { type SubmitHandler, useForm } from "react-hook-form"

import { type QuestionCreate, SurveysService } from "@/client"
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
} from "@chakra-ui/react"
import { useState } from "react"
import { FaPlus } from "react-icons/fa"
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

interface AddQuestionProps {
  campaignId: string
}

const AddQuestion = ({ campaignId }: AddQuestionProps) => {
  const [isOpen, setIsOpen] = useState(false)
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
  } = useForm<QuestionCreate>({
    mode: "onBlur",
    criteriaMode: "all",
    defaultValues: {
      name: "",
      detail: "",
      survey_campaign_id: campaignId,
      question_type_id: "",
    },
  })

  const mutation = useMutation({
    mutationFn: (data: QuestionCreate) =>
      SurveysService.createQuestion({ 
        campaignId,
        requestBody: data 
      }),
    onSuccess: () => {
      showSuccessToast("Question added successfully.")
      reset()
      setIsOpen(false)
    },
    onError: (err: ApiError) => {
      handleError(err)
    },
    onSettled: () => {
      queryClient.invalidateQueries({ queryKey: ["campaignQuestions", campaignId] })
    },
  })

  const onSubmit: SubmitHandler<QuestionCreate> = (data) => {
    // Ensure campaign ID is set
    data.survey_campaign_id = campaignId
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
      open={isOpen}
      onOpenChange={({ open }) => setIsOpen(open)}
    >
      <DialogTrigger asChild>
        <Button colorScheme="blue">
          <FaPlus fontSize="16px" />
          Add Question
        </Button>
      </DialogTrigger>
      <DialogContent>
        <form onSubmit={handleSubmit(onSubmit)}>
          <DialogHeader>
            <DialogTitle>Add Question</DialogTitle>
          </DialogHeader>
          <DialogBody>
            <Text mb={4}>
              Add a new question to this campaign.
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
              Add Question
            </Button>
          </DialogFooter>
        </form>
        <DialogCloseTrigger />
      </DialogContent>
    </DialogRoot>
  )
}

export default AddQuestion