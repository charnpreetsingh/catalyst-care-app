import { useMutation, useQuery, useQueryClient } from "@tanstack/react-query"
import { type SubmitHandler, useForm } from "react-hook-form"

import { type SurveyCampaignUpdate, type SurveyCampaignPublic, SurveysService, HospitalsService } from "@/client"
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
  IconButton,
} from "@chakra-ui/react"
import { useEffect } from "react"
import { FiEdit2 } from "react-icons/fi"
import { Checkbox } from "../ui/checkbox"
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
import useAuth from "@/hooks/useAuth"

interface EditCampaignProps {
  campaign: SurveyCampaignPublic
}

const EditCampaign = ({ campaign }: EditCampaignProps) => {
  const queryClient = useQueryClient()
  const { showSuccessToast } = useCustomToast()
  const { user } = useAuth()
  
  // Fetch hospitals
  const { data: hospitals } = useQuery({
    queryKey: ["hospitals"],
    queryFn: () => HospitalsService.readHospitals({ limit: 100 }),
  })

  const {
    register,
    handleSubmit,
    reset,
    formState: { errors, isValid, isSubmitting },
  } = useForm<SurveyCampaignUpdate>({
    mode: "onBlur",
    criteriaMode: "all",
    defaultValues: {
      name: campaign.name,
      is_active: campaign.is_active,
    },
  })

  useEffect(() => {
    reset({
      name: campaign.name,
      is_active: campaign.is_active,
    })
  }, [campaign, reset])

  const mutation = useMutation({
    mutationFn: (data: SurveyCampaignUpdate) =>
      SurveysService.updateCampaign({ 
        campaignId: campaign.id,
        requestBody: data 
      }),
    onSuccess: () => {
      showSuccessToast("Campaign updated successfully.")
      queryClient.invalidateQueries({ queryKey: ["campaigns"] })
      queryClient.invalidateQueries({ queryKey: ["campaign", campaign.id] })
    },
    onError: (err: ApiError) => {
      handleError(err)
    },
  })

  const onSubmit: SubmitHandler<SurveyCampaignUpdate> = (data) => {
    mutation.mutate(data)
  }

  return (
    <DialogRoot
      size={{ base: "xs", md: "md" }}
      placement="center"
    >
      <DialogTrigger asChild>
        <IconButton
          aria-label="Edit campaign"
          variant="ghost"
          size="sm"
        >
          <FiEdit2 />
        </IconButton>
      </DialogTrigger>
      <DialogContent>
        <form onSubmit={handleSubmit(onSubmit)}>
          <DialogHeader>
            <DialogTitle>Edit Campaign</DialogTitle>
          </DialogHeader>
          <DialogBody>
            <Text mb={4}>
              Update campaign details.
            </Text>
            <VStack gap={4}>
              <Field
                required
                invalid={!!errors.name}
                errorText={errors.name?.message}
                label="Campaign Name"
              >
                <Input
                  id="name"
                  {...register("name", {
                    required: "Campaign name is required",
                    minLength: {
                      value: 2,
                      message: "Campaign name must be at least 2 characters",
                    },
                    maxLength: {
                      value: 255,
                      message: "Campaign name must be less than 255 characters",
                    },
                  })}
                  placeholder="Enter campaign name"
                  type="text"
                />
              </Field>

              {user?.is_superuser && hospitals && (
                <Field label="Hospital">
                  <Input
                    value={hospitals.find(h => h.id === campaign.hospital_id)?.name || ""}
                    disabled
                    style={{
                      backgroundColor: "#f0f0f0",
                      cursor: "not-allowed",
                    }}
                  />
                </Field>
              )}

              <Field colorPalette="teal">
                <Checkbox
                  {...register("is_active")}
                  defaultChecked={campaign.is_active}
                >
                  Active Campaign
                </Checkbox>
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
              Update Campaign
            </Button>
          </DialogFooter>
        </form>
        <DialogCloseTrigger />
      </DialogContent>
    </DialogRoot>
  )
}

export default EditCampaign