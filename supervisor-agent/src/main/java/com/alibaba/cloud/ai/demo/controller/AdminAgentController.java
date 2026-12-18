/*
 * Copyright 2025 the original author or authors.
 *
 * Licensed under the Apache License, Version 2.0 (the "License");
 * you may not use this file except in compliance with the License.
 * You may obtain a copy of the License at
 *
 *      https://www.apache.org/licenses/LICENSE-2.0
 *
 * Unless required by applicable law or agreed to in writing, software
 * distributed under the License is distributed on an "AS IS" BASIS,
 * WITHOUT WARRANTIES OR CONDITIONS OF ANY KIND, either express or implied.
 * See the License for the specific language governing permissions and
 * limitations under the License.
 */

package com.alibaba.cloud.ai.demo.controller;

import java.util.Map;

import com.alibaba.cloud.ai.graph.CompiledGraph;
import com.alibaba.cloud.ai.graph.NodeOutput;
import com.alibaba.cloud.ai.graph.RunnableConfig;
import com.alibaba.cloud.ai.graph.agent.flow.agent.LlmRoutingAgent;
import com.alibaba.cloud.ai.graph.streaming.StreamingOutput;
import org.slf4j.Logger;
import org.slf4j.LoggerFactory;
import reactor.core.publisher.Flux;
import reactor.core.publisher.Sinks;

import org.springframework.beans.factory.annotation.Qualifier;
import org.springframework.http.MediaType;
import org.springframework.http.codec.ServerSentEvent;
import org.springframework.web.bind.annotation.RequestMapping;
import org.springframework.web.bind.annotation.RequestParam;
import org.springframework.web.bind.annotation.RestController;

@RequestMapping("/api/admin")
@RestController
public class AdminAgentController {

	private static final Logger logger = LoggerFactory.getLogger(AdminAgentController.class);
	private final LlmRoutingAgent adminAgent;

	public AdminAgentController(@Qualifier("adminAgentBean") LlmRoutingAgent adminAgent) {
		this.adminAgent = adminAgent;
	}

	/**
	 * chat — 网关含业务子智能体（含订单）及 CronTaskParseAgent
	 * curl "http://localhost:10008/api/admin/chat?chat_id=1&user_id=123&user_query=..."
	 */
	@RequestMapping(path="/chat", produces = MediaType.TEXT_EVENT_STREAM_VALUE)
	public Flux<ServerSentEvent<String>> chat(@RequestParam(name = "chat_id") String chatID,
			@RequestParam(name = "user_query") String userQuery,
			@RequestParam(name = "user_id", defaultValue = "") String userID) throws Exception {

		logger.info("Received admin user query: {}", userQuery);

		try {
			RunnableConfig runnableConfig = RunnableConfig.builder()
					.threadId(chatID)
					.addMetadata("user_id", userID)
					.build();

			String userInput = userQuery + "<userId>" + userID + "</userId>";
			Map<String, Object> input = Map.of("input", userInput, "chat_id", chatID, "user_id", userID);

			Sinks.Many<ServerSentEvent<String>> sink = Sinks.many().unicast().onBackpressureBuffer();
			CompiledGraph compiledGraph = adminAgent.getAndCompileGraph();
			Flux<NodeOutput> result = compiledGraph.fluxStream(input, runnableConfig);
			processStream(result, sink);

			return sink.asFlux()
					.doOnCancel(() -> logger.info("Client disconnected from stream"))
					.doOnError(e -> logger.error("Error occurred during streaming", e));
		}
		catch (Exception e) {
			logger.error("Failed to process user query: {}", userQuery, e);
			return Flux.just(ServerSentEvent.builder("系统处理出现错误，请稍后重试。").build());
		}
	}

	public void processStream(Flux<NodeOutput> generator, Sinks.Many<ServerSentEvent<String>> sink) {
		generator
				.doOnNext(output -> logger.info("output = {}", output))
				.filter(output -> output instanceof StreamingOutput streaming
						&& ("a2aNode".equals(output.node()) || "llm".equals(output.node()))
						&& streaming.chunk() != null
						&& !streaming.chunk().isEmpty())
				.cast(StreamingOutput.class)
				.map(StreamingOutput::chunk)
				.filter(content -> !content.equals("Agent State: submitted"))
				.map(content -> ServerSentEvent.builder(content).build())
				.doOnNext(sink::tryEmitNext)
				.doOnError(e -> {
					logger.error("Unexpected error in stream processing: {}", e.getMessage(), e);
					sink.tryEmitNext(ServerSentEvent.builder("系统处理出现错误，请稍后重试。").build());
				})
				.doOnComplete(() -> {
					logger.info("Stream processing completed successfully");
					sink.tryEmitComplete();
				})
				.subscribe(
						null,
						e -> {
							logger.error("Stream processing failed: {}", e.getMessage(), e);
							sink.tryEmitError(e);
						}
				);
	}

}
