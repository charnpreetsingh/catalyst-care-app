import { Container, Heading, Stack, Text, Box, HStack, Badge, Spinner, Center, IconButton, Button } from "@chakra-ui/react"
import { useQuery, useMutation, useQueryClient } from "@tanstack/react-query"
import { createFileRoute, Link } from "@tanstack/react-router"
import { FiArrowLeft, FiTrash2 } from "react-icons/fi"
import { SurveysService, type QuestionPublic, type ApiError } from "@/client"
import useAuth from "@/hooks/useAuth"
import AddQuestion from "@/components/Admin/AddQuestion"
import EditQuestion from "@/components/Admin/EditQuestion"
import useCustomToast from "@/hooks/useCustomToast"
import { handleError } from "@/utils"
import {
  DialogRoot,
  DialogContent,
  DialogHeader,
  DialogTitle,
  DialogBody,
  DialogFooter,
  DialogActionTrigger,
  DialogCloseTrigger,
} from "@/components/ui/dialog"
import { useState } from "react"

export const Route = createFileRoute("/_layout/campaigns-detail/$campaignId")({
  component: CampaignQuestions,
})

function CampaignQuestions() {
  const { campaignId } = Route.useParams()
  const { user } = useAuth()
  const isAdmin = user?.is_superuser
  const queryClient = useQueryClient()
  const { showSuccessToast } = useCustomToast()
  const [deleteQuestionId, setDeleteQuestionId] = useState<string | null>(null)

  // Fetch campaign details
  const { data: campaign, isLoading: isLoadingCampaign } = useQuery({
    queryKey: ["campaign", campaignId],
    queryFn: () => SurveysService.readCampaign({ campaignId }),
    enabled: !!campaignId && !!user,
  })

  // Fetch campaign questions
  const { data: questions, isLoading: isLoadingQuestions } = useQuery({
    queryKey: ["campaignQuestions", campaignId],
    queryFn: () => SurveysService.readCampaignQuestions({ campaignId }),
    enabled: !!campaignId && !!user,
  })

  // Fetch question types
  const { data: questionTypes } = useQuery({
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

  // Delete question mutation
  const deleteQuestionMutation = useMutation({
    mutationFn: (questionId: string) =>
      SurveysService.deleteQuestion({ questionId }),
    onSuccess: () => {
      showSuccessToast("Question deleted successfully.")
      queryClient.invalidateQueries({ queryKey: ["campaignQuestions", campaignId] })
      setDeleteQuestionId(null)
    },
    onError: (err: ApiError) => {
      handleError(err)
      setDeleteQuestionId(null)
    },
  })

  if (!isAdmin) {
    return (
      <Container maxW="container.lg" py={8}>
        <Box p={8} textAlign="center" color="gray.600">
          <Text>Access denied. Admin privileges required.</Text>
        </Box>
      </Container>
    )
  }

  if (isLoadingCampaign || isLoadingQuestions) {
    return (
      <Center h="50vh">
        <Spinner size="xl" />
      </Center>
    )
  }

  const getQuestionTypeColor = (typeName: string) => {
    switch (typeName) {
      case "rating":
        return "blue"
      case "yes_no":
        return "green"
      case "templated":
        return "purple"
      case "free_form":
        return "orange"
      default:
        return "gray"
    }
  }

  const getQuestionTypeLabel = (typeName: string) => {
    switch (typeName) {
      case "rating":
        return "Rating"
      case "yes_no":
        return "Yes/No"
      case "templated":
        return "Templated"
      case "free_form":
        return "Free Form"
      default:
        return typeName
    }
  }

  return (
    <Container maxW="container.lg" py={8}>
      <Stack gap={6}>
        <HStack justify="space-between" align="start">
          <Box>
            <Link to="/campaigns">
              <Button variant="ghost" size="sm" mb={2}>
                <FiArrowLeft />
                Back to Campaigns
              </Button>
            </Link>
            <Heading size="lg">{campaign?.name}</Heading>
            <HStack mt={2} gap={2}>
              <Badge colorScheme={campaign?.is_active ? "green" : "gray"}>
                {campaign?.is_active ? "Active" : "Inactive"}
              </Badge>
              <Text color="gray.600" fontSize="sm">
                {questions?.length || 0} questions
              </Text>
            </HStack>
          </Box>
          <AddQuestion campaignId={campaignId} />
        </HStack>

        {questions && questions.length > 0 ? (
          <Stack gap={4}>
            {questions.map((question: QuestionPublic, index: number) => (
              <Box 
                key={question.id} 
                p={4} 
                borderWidth={1} 
                borderRadius="md" 
                borderColor="gray.200" 
                bg="white"
              >
                <HStack justify="space-between" align="start">
                  <Box flex={1}>
                    <HStack gap={3} align="start">
                      <Text fontWeight="bold" color="gray.500" fontSize="lg">
                        {index + 1}.
                      </Text>
                      <Box flex={1}>
                        <Text fontWeight="semibold" fontSize="lg">
                          {question.name}
                        </Text>
                        {question.detail && (
                          <Text fontSize="sm" color="gray.600" mt={1}>
                            {question.detail}
                          </Text>
                        )}
                        {questionTypes && (
                          <Badge 
                            mt={2} 
                            colorScheme={getQuestionTypeColor(
                              questionTypes.find((qt: any) => qt.id === question.question_type_id)?.name || ""
                            )}
                          >
                            {getQuestionTypeLabel(
                              questionTypes.find((qt: any) => qt.id === question.question_type_id)?.name || ""
                            )}
                          </Badge>
                        )}
                      </Box>
                    </HStack>
                  </Box>
                  
                  <HStack gap={2}>
                    <EditQuestion question={question} campaignId={campaignId} />
                    <IconButton
                      aria-label="Delete question"
                      variant="ghost"
                      size="sm"
                      colorScheme="red"
                      onClick={() => setDeleteQuestionId(question.id)}
                    >
                      <FiTrash2 />
                    </IconButton>
                  </HStack>
                </HStack>
              </Box>
            ))}
          </Stack>
        ) : (
          <Box p={8} textAlign="center" color="gray.600" borderWidth={1} borderRadius="md" borderColor="gray.200">
            <Text>No questions added yet.</Text>
            <Text fontSize="sm" mt={2}>
              Add questions to start building your feedback survey.
            </Text>
          </Box>
        )}
      </Stack>

      {/* Delete Question Confirmation Dialog */}
      <DialogRoot
        open={!!deleteQuestionId}
        onOpenChange={({ open }) => !open && setDeleteQuestionId(null)}
      >
        <DialogContent>
          <DialogHeader>
            <DialogTitle>Delete Question</DialogTitle>
          </DialogHeader>
          <DialogBody>
            <Text>
              Are you sure you want to delete this question? This action cannot be undone.
            </Text>
          </DialogBody>
          <DialogFooter gap={2}>
            <DialogActionTrigger asChild>
              <Button variant="outline">Cancel</Button>
            </DialogActionTrigger>
            <Button
              colorScheme="red"
              onClick={() => {
                if (deleteQuestionId) {
                  deleteQuestionMutation.mutate(deleteQuestionId)
                }
              }}
              loading={deleteQuestionMutation.isPending}
            >
              Delete
            </Button>
          </DialogFooter>
          <DialogCloseTrigger />
        </DialogContent>
      </DialogRoot>
    </Container>
  )
}