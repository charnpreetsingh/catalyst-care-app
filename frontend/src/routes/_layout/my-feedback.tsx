import { Container, Heading, Stack, Text, Box, HStack, Badge, Spinner, Center } from "@chakra-ui/react"
import { useQuery } from "@tanstack/react-query"
import { createFileRoute } from "@tanstack/react-router"
import { format } from "date-fns"
import { FiCalendar, FiMessageSquare } from "react-icons/fi"
import { FeedbackService } from "@/client"
import useAuth from "@/hooks/useAuth"

export const Route = createFileRoute("/_layout/my-feedback")({
  component: MyFeedbackHistory,
})

function MyFeedbackHistory() {
  const { user } = useAuth()

  const { data: feedbackHistory, isLoading } = useQuery({
    queryKey: ["myFeedback"],
    queryFn: () => FeedbackService.readMyFeedback({ limit: 100 }),
    enabled: !!user,
  })

  if (isLoading) {
    return (
      <Center h="50vh">
        <Spinner size="xl" />
      </Center>
    )
  }

  const getResponseDisplay = (response: any) => {
    const type = response.question?.type?.toLowerCase()
    
    switch (type) {
      case "rating":
        return (
          <Badge colorScheme="blue" fontSize="md" px={3} py={1}>
            Rating: {response.response_value}/10
          </Badge>
        )
      case "yes_no":
        return (
          <Badge 
            colorScheme={response.response_value ? "green" : "red"} 
            fontSize="md" 
            px={3} 
            py={1}
          >
            {response.response_value ? "Yes" : "No"}
          </Badge>
        )
      default:
        return (
          <Text fontSize="sm" color="gray.700" mt={2}>
            {response.response_value}
          </Text>
        )
    }
  }

  return (
    <Container maxW="container.lg" py={8}>
      <Stack gap={6}>
        <Box>
          <Heading size="lg">My Feedback History</Heading>
          <Text color="gray.600" mt={2}>
            View all feedback you've submitted
          </Text>
        </Box>

        {feedbackHistory && feedbackHistory.length > 0 ? (
          <Stack gap={4}>
            {feedbackHistory.map((feedback: any) => (
              <Box key={feedback.id} p={4} borderWidth={1} borderRadius="md" borderColor="gray.200" bg="white">
                <Stack gap={3}>
                  <HStack justify="space-between" align="start">
                    <Box flex={1}>
                      <Text fontWeight="semibold" fontSize="lg">
                        {feedback.question.name}
                      </Text>
                      {feedback.question.detail && (
                        <Text fontSize="sm" color="gray.600" mt={1}>
                          {feedback.question.detail}
                        </Text>
                      )}
                    </Box>
                    <Badge colorScheme="purple" fontSize="xs">
                      {feedback.question.campaign}
                    </Badge>
                  </HStack>

                  <Box>{getResponseDisplay(feedback)}</Box>

                  <HStack gap={4} fontSize="sm" color="gray.500">
                    <HStack gap={1}>
                      <FiCalendar />
                      <Text>
                        {format(new Date(feedback.submission_time), "PPP")}
                      </Text>
                    </HStack>
                    <HStack gap={1}>
                      <FiMessageSquare />
                      <Text>Visit #{feedback.visit_id.slice(0, 8)}</Text>
                    </HStack>
                  </HStack>
                </Stack>
              </Box>
            ))}
          </Stack>
        ) : (
          <Box p={8} textAlign="center" color="gray.600">
            <Text>No feedback submitted yet.</Text>
            <Text fontSize="sm" mt={2}>
              Your feedback history will appear here after you submit responses.
            </Text>
          </Box>
        )}
      </Stack>
    </Container>
  )
}