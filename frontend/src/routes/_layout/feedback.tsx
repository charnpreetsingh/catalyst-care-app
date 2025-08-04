import { Container, Heading, Stack, Text, Box, Spinner, Center, Button } from "@chakra-ui/react"
import { useQuery, useMutation, useQueryClient } from "@tanstack/react-query"
import { createFileRoute } from "@tanstack/react-router"
import { useState } from "react"
import { FeedbackService, SurveysService, type ApiError } from "@/client"
import { PatientVisitCard } from "@/components/Feedback/PatientVisitCard"
import { FeedbackQuestionForm } from "@/components/Feedback/FeedbackQuestionForm"
import useAuth from "@/hooks/useAuth"
import { handleError } from "@/utils"

export const Route = createFileRoute("/_layout/feedback")({
  component: PatientFeedback,
})

function PatientFeedback() {
  const { user } = useAuth()
  const queryClient = useQueryClient()
  const [selectedVisit, setSelectedVisit] = useState<any>(null)
  const [currentQuestionIndex, setCurrentQuestionIndex] = useState(0)

  // Fetch patient's visits
  const { data: visits, isLoading: visitsLoading } = useQuery({
    queryKey: ["patientVisits", user?.id],
    queryFn: () => FeedbackService.readVisits(),
    enabled: !!user,
  })

  // Fetch questions for the selected visit's campaign
  const { data: questions, isLoading: questionsLoading } = useQuery({
    queryKey: ["campaignQuestions", selectedVisit?.campaign_id],
    queryFn: () => SurveysService.readCampaignQuestions({
      campaignId: selectedVisit!.campaign_id,
    }),
    enabled: !!selectedVisit?.campaign_id,
  })

  // Submit feedback mutation
  const submitFeedbackMutation = useMutation({
    mutationFn: async ({ questionId, value }: { questionId: string; value: any }) => {
      if (!selectedVisit) throw new Error("No visit selected")
      
      // Use direct fetch since the generated client has issues
      const apiUrl = import.meta.env.VITE_API_URL || "";
      const response = await fetch(`${apiUrl}/api/v1/feedback/responses/submit/`, {
        method: "POST",
        headers: {
          "Content-Type": "application/json",
          Authorization: `Bearer ${localStorage.getItem("access_token")}`,
        },
        body: JSON.stringify({
          question_id: questionId,
          visit_id: selectedVisit.id,
          response_type: getResponseType(questions![currentQuestionIndex]),
          response_value: value,
        }),
      });
      
      if (!response.ok) {
        const error = await response.json();
        throw new Error(error.detail || "Failed to submit feedback");
      }
      
      return response.json();
    },
    onSuccess: () => {
      // Move to next question or complete
      if (currentQuestionIndex < (questions?.length || 0) - 1) {
        setCurrentQuestionIndex(currentQuestionIndex + 1)
      } else {
        // All questions answered
        queryClient.invalidateQueries({ queryKey: ["myFeedback"] })
        queryClient.invalidateQueries({ queryKey: ["patientVisits"] })
        setSelectedVisit(null)
        setCurrentQuestionIndex(0)
      }
    },
    onError: (error) => {
      handleError(error as ApiError)
    },
  })

  const getResponseType = (question: any) => {
    const type = question.question_type?.name?.toLowerCase()
    switch (type) {
      case "rating":
        return "rating"
      case "yes_no":
        return "yes_no"
      case "free_form":
      case "templated":
        return "free_form"
      default:
        return "free_form"
    }
  }

  if (visitsLoading) {
    return (
      <Center h="50vh">
        <Spinner size="xl" />
      </Center>
    )
  }

  const currentQuestion = questions?.[currentQuestionIndex]
  const hasVisits = visits && visits.length > 0
  const visitsWithCampaigns = visits?.filter((v: any) => v.campaign_id && !v.has_feedback) || []
  const hasUnsubmittedVisits = visitsWithCampaigns.length > 0

  return (
    <Container maxW="container.lg" py={8}>
      <Stack gap={6}>
        <Box>
          <Heading size="lg">Patient Feedback</Heading>
          <Text color="gray.600" mt={2}>
            Provide feedback for your recent visits
          </Text>
        </Box>

        {!selectedVisit ? (
          <Stack gap={4}>
            <Text fontWeight="medium">Select a visit to provide feedback:</Text>
            {hasVisits ? (
              <>
                {!hasUnsubmittedVisits && (
                  <Box p={4} bg="blue.50" borderRadius="md" borderWidth={1} borderColor="blue.200">
                    <Text color="blue.800">
                      {visits?.some((v: any) => v.campaign_id) 
                        ? "You have already submitted feedback for all your visits with assigned campaigns. Thank you!"
                        : "No visits have feedback campaigns assigned yet. Please check back later."}
                    </Text>
                  </Box>
                )}
                {visits?.map((visit: any) => {
                  // Only show visits with campaigns
                  if (!visit.campaign_id) return null;
                  return (
                    <PatientVisitCard
                      key={visit.id}
                      visit={visit}
                      onSelectVisit={visit.has_feedback ? undefined : () => setSelectedVisit(visit)}
                      isSelected={selectedVisit?.id === visit.id}
                    />
                  );
                })}
              </>
            ) : (
              <Box p={8} textAlign="center" color="gray.600">
                <Text>No visits found. Visit history will appear here after your appointments.</Text>
              </Box>
            )}
          </Stack>
        ) : questionsLoading ? (
          <Center h="200px">
            <Spinner size="lg" />
          </Center>
        ) : currentQuestion ? (
          <Stack gap={4}>
            <Box>
              <Text fontSize="lg" fontWeight="medium">{selectedVisit?.campaign?.name}</Text>
              <Text fontSize="sm" color="gray.600" mt={1}>
                Question {currentQuestionIndex + 1} of {questions?.length}
              </Text>
            </Box>
            <FeedbackQuestionForm
              question={currentQuestion}
              onSubmit={(value) => 
                submitFeedbackMutation.mutate({ 
                  questionId: currentQuestion.id, 
                  value 
                })
              }
              isSubmitting={submitFeedbackMutation.isPending}
            />
            <Button 
              variant="ghost" 
              size="sm" 
              onClick={() => {
                setSelectedVisit(null)
                setCurrentQuestionIndex(0)
              }}
            >
              Back to visits
            </Button>
          </Stack>
        ) : selectedVisit && !questions?.length ? (
          <Box p={8} textAlign="center" color="gray.600">
            <Text>No questions available for this campaign.</Text>
            <Button 
              variant="ghost" 
              size="sm" 
              mt={4}
              onClick={() => setSelectedVisit(null)}
            >
              Back to visits
            </Button>
          </Box>
        ) : (
          <Box p={8} textAlign="center" color="green.600">
            <Text fontWeight="medium">Thank you for your feedback!</Text>
          </Box>
        )}
      </Stack>
    </Container>
  )
}