# Stylization ​
Apply a unique style to an existing model. Once the task moves out of the waiting queue, it typically completes within a few seconds. This task costs 20 credits.

## Endpoint ​

## Parameters ​

### Required parameters ​
type: This field must be set to stylize_model.
style: Applies a unique style to the model. Only the following four values are supported.
lego: Alters the model to look like Lego bricks.
voxel: Converts the model to a voxel-based form.
voronoi: Applies a Voronoi diagram effect to the model.
minecraft: Outputs a schem file for Minecraft.
original_model_task_id: The task_id of a previous task. Only these task types are supported:
text_to_model
image_to_model
multiview_to_model
texture_model
refine_model
import_model
animate_rig
animate_retarget

### Optional parameters ​
block_size: Grid size. Range is 32 to 128, and the default is 80. Currently only for minecraft.

## Returns ​
task_id: The identifier for the successfully submitted task.
