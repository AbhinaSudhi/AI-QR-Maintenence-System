package com.example.fixitworker

import retrofit2.Call
import retrofit2.http.Body
import retrofit2.http.GET
import retrofit2.http.POST
import retrofit2.http.Query

interface ApiService {
    @POST("api/worker/login")
    fun login(@Body request: LoginRequest): Call<LoginResponse>

    @GET("api/worker/tasks")
    fun getTasks(@Query("specialization") specialization: String): Call<TasksResponse>

    @POST("api/task/accept")
    fun acceptTask(@Body request: TaskActionRequest): Call<ActionResponse>

    @POST("api/task/resolve")
    fun resolveTask(@Body request: TaskActionRequest): Call<ActionResponse>
}

data class LoginRequest(val username: String, val password: String)
data class LoginResponse(val success: Boolean, val user: UserInfo?, val error: String?)
data class UserInfo(val id: Int, val username: String, val specialization: String)

data class TasksResponse(val success: Boolean, val tasks: List<Task>)
data class Task(
    val id: Int,
    val referenceId: String,
    val flatId: String,
    val block: String,
    val description: String,
    val urgency: String,
    val category: String,
    val status: String,
    val photoUrl: String?
)

data class TaskActionRequest(val complaint_id: Int, val worker_id: Int? = null)
data class ActionResponse(val success: Boolean, val message: String)
